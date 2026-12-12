import glob
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
TMP_DIR = os.path.join(ROOT, "logs", "cinema_master_tmp")
STATE_FP = os.path.join(ROOT, "data", "cinema_mastered_state.json")

WAVE2_PRIORITY = [
    os.path.join(VIRAL_DIR, "Codex_Viral_CDX-004.mp4"),
    os.path.join(VIRAL_DIR, "Codex_Viral_CDX-005.mp4"),
    os.path.join(VIRAL_DIR, "Codex_Viral_CDX-006.mp4"),
    os.path.join(VIRAL_DIR, "Tarot_Viral_02.mp4"),
    os.path.join(VAULT_DIR, "Week_08_Sovereign_Alignment.mp4"),
]

os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(os.path.dirname(STATE_FP), exist_ok=True)


def detect_nvenc(ffmpeg):
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10)
        if "h264_nvenc" not in (r.stdout or ""):
            return False
        # Quick 0.2s real GPU smoke test on RTX 2050
        test_out = os.path.join(TMP_DIR, "_nvenc_test.mp4")
        t = subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.2",
                "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19", test_out,
            ],
            capture_output=True, text=True, timeout=15,
        )
        if os.path.exists(test_out):
            try:
                os.remove(test_out)
            except Exception:
                pass
        return t.returncode == 0
    except Exception:
        return False


def file_sig(fp):
    st = os.stat(fp)
    return f"{int(st.st_size)}:{int(st.st_mtime)}"


def safe_replace(tmp_mp4, dst_mp4):
    for attempt in range(5):
        try:
            if os.path.exists(dst_mp4):
                os.chmod(dst_mp4, stat.S_IWRITE)
            os.replace(tmp_mp4, dst_mp4)
            return True
        except PermissionError:
            time.sleep(0.8 * (attempt + 1))
    try:
        with open(tmp_mp4, "rb") as sf, open(dst_mp4, "wb") as df:
            shutil.copyfileobj(sf, df)
        os.remove(tmp_mp4)
        return True
    except Exception as ex:
        print(f"  [LOCK WARN] Could not replace {os.path.basename(dst_mp4)}: {ex}")
        return False


def master_video(fp, ffmpeg, use_nvenc):
    bn = os.path.basename(fp)
    is_short = (os.path.dirname(os.path.abspath(fp)) == os.path.abspath(VIRAL_DIR)) or ("Viral" in bn) or ("Tarot" in bn)
    tmp_out = os.path.join(TMP_DIR, bn + ".master.mp4")
    if os.path.exists(tmp_out):
        try:
            os.remove(tmp_out)
        except Exception:
            pass

    # 4K Vertical (2160x3840) for Shorts & 4K UHD (3840x2160) for Long-Form triggers YouTube VP9/AV1 high-bitrate tier
    scale_expr = (
        "scale=2160:3840:flags=lanczos:force_original_aspect_ratio=decrease,"
        "pad=2160:3840:(ow-iw)/2:(oh-ih)/2:black"
        if is_short
        else "scale=3840:2160:flags=lanczos:force_original_aspect_ratio=decrease,"
             "pad=3840:2160:(ow-iw)/2:(oh-ih)/2:black"
    )
    vf = (
        f"{scale_expr},"
        "eq=contrast=1.07:saturation=1.16:gamma=0.98,"
        "unsharp=5:5:0.65:5:5:0.0,"
        "vignette=PI/6,"
        "format=yuv420p"
    )
    # Broadcast -14 LUFS stereo mastering for YouTube/TikTok harmonic clarity
    af = "loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000"

    if use_nvenc:
        v_codec = [
            "-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq",
            "-rc", "vbr", "-cq", "17", "-b:v", "0", "-maxrate", "45M", "-bufsize", "90M",
            "-profile:v", "high",
        ]
    else:
        v_codec = [
            "-c:v", "libx264", "-preset", "medium" if is_short else "fast",
            "-crf", "16", "-profile:v", "high", "-level:v", "5.2",
        ]

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", fp,
        "-vf", vf,
        "-af", af,
        *v_codec,
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        tmp_out,
    ]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(tmp_out) or os.path.getsize(tmp_out) < 500_000:
        print(f"  [MASTER ERR] {bn}: {(r.stderr or '')[:140]}")
        if os.path.exists(tmp_out):
            try:
                os.remove(tmp_out)
            except Exception:
                pass
        return False

    ok = safe_replace(tmp_out, fp)
    if ok:
        mb = round(os.path.getsize(fp) / 1048576.0, 1)
        sec = round(time.time() - t0, 1)
        tag = "4K_VERTICAL_2160x3840" if is_short else "4K_UHD_3840x2160"
        print(f"  [CINEMA MASTERED] {bn:<34} | {tag} | -14LUFS | {mb} MB | {sec}s ({'NVENC' if use_nvenc else 'CPU'})")
    return ok


def main():
    limit = 5
    priority_w2 = "--priority-wave2" in sys.argv
    for i, a in enumerate(sys.argv):
        if a == "--limit" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            limit = int(sys.argv[i + 1])

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("  [ABORT] ffmpeg not found in PATH.")
        return

    use_nvenc = detect_nvenc(ffmpeg)
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {"mastered": {}}
    mastered = state.get("mastered") or {}

    all_files = []
    if priority_w2:
        for p in WAVE2_PRIORITY:
            if os.path.exists(p):
                all_files.append(p)
    for fp in sorted(glob.glob(os.path.join(VIRAL_DIR, "*.mp4"))) + sorted(glob.glob(os.path.join(VAULT_DIR, "*.mp4"))):
        if fp not in all_files and ".tmp." not in fp and ".master." not in fp:
            all_files.append(fp)

    pending = [fp for fp in all_files if mastered.get(os.path.basename(fp), {}).get("sig") != file_sig(fp)]

    print("=" * 78)
    print(f" CINEMA MASTERING ENGINE | Encoder={'RTX_NVENC_HQ' if use_nvenc else 'CPU_H264_CRF16'} | Pending={len(pending)}/{len(all_files)} | Limit={limit}")
    print("=" * 78)

    done = 0
    for fp in pending[:limit]:
        if master_video(fp, ffmpeg, use_nvenc):
            mastered[os.path.basename(fp)] = {
                "path": fp,
                "sig": file_sig(fp),
                "mastered_utc": datetime.now(timezone.utc).isoformat(),
                "spec": "4K_BT709_LOUDNORM_14LUFS_320K",
            }
            done += 1
            state["mastered"] = mastered
            state["updated_utc"] = datetime.now(timezone.utc).isoformat()
            with open(STATE_FP, "w", encoding="utf-8", newline="\n") as f:
                json.dump(state, f, indent=2)

    rem = max(0, len(pending) - done)
    print("-" * 78)
    print(f" [MASTERING DONE] UpgradedThisRun={done} | TotalCinemaMastered={len(mastered)} | RemainingQueue={rem}")
    print("=" * 78)


if __name__ == "__main__":
    main()
