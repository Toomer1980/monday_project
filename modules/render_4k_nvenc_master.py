import argparse
import hashlib
import math
import os
import shutil
import struct
import subprocess
import wave
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")

PALETTES = [
    ((3, 8, 22), (56, 189, 248), (52, 211, 153), (125, 211, 252)),
    ((11, 6, 28), (192, 132, 252), (250, 204, 21), (56, 189, 248)),
    ((3, 18, 22), (45, 212, 191), (250, 204, 21), (167, 243, 208)),
    ((18, 6, 20), (244, 114, 182), (56, 189, 248), (253, 224, 71)),
]
FREQS = [432.0, 528.0, 639.0, 741.0, 852.0]


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def get_font(sz: int):
    for name in ("arialbd.ttf", "consolab.ttf", "segoeui.ttf"):
        fp = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def probe_nvenc(ff: str) -> bool:
    try:
        r = subprocess.run(
            [ff, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1",
             "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, text=True, timeout=10,
        )
        return r.returncode == 0
    except Exception:
        return False


def render_hd_thumbnail(title: str, subtitle: str, out_png: str, palette_idx: int = 0) -> str:
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    bg, edge_col, node_col, glow_col = PALETTES[palette_idx % len(PALETTES)]
    w, h = 2560, 1440
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    cx, cy = w // 2, int(h * 0.44)

    for r in range(120, 920, 75):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(18, 72, 112), width=4)

    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]
    a1, a2, a3 = 0.62 + palette_idx * 0.35, 0.48, 0.31
    c1, s1, c2, s2, c3, s3 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2), math.cos(a3), math.sin(a3)
    proj = []
    for v in verts:
        x, y, z, w4 = v
        x, w4 = x * c1 - w4 * s1, x * s1 + w4 * c1
        y, z = y * c2 - z * s2, y * s2 + z * c2
        x, z = x * c3 - z * s3, x * s3 + z * c3
        f4 = 2.7 / (2.7 - w4)
        x, y, z = x * f4, y * f4, z * f4
        f3 = 3.1 / (3.1 - z)
        proj.append((cx + x * 390 * f3, cy + y * 390 * f3))

    for ia, ib in edges:
        d.line([proj[ia], proj[ib]], fill=glow_col, width=10)
        d.line([proj[ia], proj[ib]], fill=edge_col, width=5)
    for px, py in proj:
        d.ellipse((px - 16, py - 16, px + 16, py + 16), fill=node_col, outline=(255, 255, 255), width=3)

    f_badge, f_main, f_sub = get_font(46), get_font(96), get_font(50)
    d.rounded_rectangle((90, 70, 960, 165), radius=24, fill=(8, 32, 58), outline=node_col, width=5)
    d.text((130, 92), "4K UHD // 432Hz SOVEREIGN MASTER", fill=node_col, font=f_badge)

    d.rounded_rectangle((85, 1085, 2475, 1365), radius=28, fill=(5, 16, 34), outline=edge_col, width=6)
    d.text((135, 1120), (title or "ORACLE SYSTEMS 4D TRANSMISSION").upper()[:38], fill=(240, 249, 255), font=f_main)
    d.text((135, 1255), (subtitle or "ORACLE SYSTEMS LLC // 4D/5D HARMONIC VAULT")[:68], fill=node_col, font=f_sub)

    img.resize((1280, 720), Image.Resampling.LANCZOS).save(out_png, "PNG", optimize=True)
    return out_png


def make_seamless_stereo_wav(wav_path: str, base_hz: float, loop_sec: int = 10, sr: int = 24000):
    n = int(loop_sec * sr)
    f_l, f_r, f_sub, f_hi = round(base_hz), round(base_hz + 4.0), round(base_hz * 0.5), round(base_hz * 1.25)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        two_pi = 2.0 * math.pi
        for i in range(n):
            t = i / sr
            lfo = 0.88 + 0.12 * math.sin(two_pi * 0.2 * t)
            left = (0.50 * math.sin(two_pi * f_l * t) + 0.28 * math.sin(two_pi * f_sub * t) + 0.22 * math.sin(two_pi * f_hi * t)) * lfo * 0.42
            right = (0.50 * math.sin(two_pi * f_r * t) + 0.28 * math.sin(two_pi * f_sub * t) + 0.22 * math.sin(two_pi * f_hi * t)) * lfo * 0.42
            buf += struct.pack("<hh", int(max(-32767, min(32767, left * 32767))), int(max(-32767, min(32767, right * 32767))))
        wf.writeframes(buf)


def sha256_file(fp: str) -> str:
    h = hashlib.sha256()
    with open(fp, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_resolution(fp: str) -> str:
    ff = find_ffmpeg()
    if not ff or not os.path.exists(fp):
        return "UNKNOWN"
    try:
        r = subprocess.run([ff, "-hide_banner", "-i", fp], capture_output=True, text=True, timeout=10)
        import re
        m = re.search(r"(\d{3,4}x\d{3,4})", r.stderr or "")
        return m.group(1) if m else "UNKNOWN"
    except Exception:
        return "UNKNOWN"


def render_4k_full_length(title: str, out_mp4: str, out_thumb: str, minutes: int = 10, palette_idx: int = 0, base_hz: float = 432.0):
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    render_hd_thumbnail(title, f"ORACLE SYSTEMS 4D/5D // {int(base_hz)}Hz BINAURAL // {minutes} MIN 4K MASTER", out_thumb, palette_idx=palette_idx)

    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 5_000_000:
        mb = round(os.path.getsize(out_mp4) / (1024 * 1024), 2)
        res_s = probe_resolution(out_mp4)
        print(f"[SKIP 4K] Existing master valid: {os.path.basename(out_mp4)} ({mb} MB | {res_s})")
        return {"ok": True, "mp4": out_mp4, "thumb": out_thumb, "mb": mb, "resolution": res_s, "sha256": sha256_file(out_mp4), "skipped": True}

    ff = find_ffmpeg()
    if not ff:
        return {"ok": False, "error": "ffmpeg_missing"}

    use_nvenc = probe_nvenc(ff)
    vcodec = "h264_nvenc" if use_nvenc else "libx264"
    v_extra = ["-preset", "p4", "-cq", "20", "-b:v", "14M", "-maxrate", "20M"] if use_nvenc else ["-preset", "veryfast", "-crf", "20"]

    loop_sec, fps, w, h = 10, 24, 1920, 1080
    total_frames = loop_sec * fps
    bg, edge_col, node_col, glow_col = PALETTES[palette_idx % len(PALETTES)]
    f_hdr, f_sub = get_font(42), get_font(26)

    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]

    loop_mp4 = out_mp4 + ".loop4k.mp4"
    wav_fp = out_mp4 + ".loop.wav"
    make_seamless_stereo_wav(wav_fp, base_hz=base_hz, loop_sec=loop_sec)

    cmd_loop = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-vf", "scale=3840:2160:flags=lanczos,unsharp=5:5:0.6:3:3:0.3",
        "-c:v", vcodec, *v_extra, "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        loop_mp4,
    ]
    proc = subprocess.Popen(cmd_loop, stdin=subprocess.PIPE)
    two_pi = 2.0 * math.pi
    for fi in range(total_frames):
        phase = (fi / total_frames) * two_pi
        img = Image.new("RGB", (w, h), bg)
        d = ImageDraw.Draw(img)
        cx, cy = w // 2, int(h * 0.46)
        pulse = 1.0 + 0.055 * math.sin(phase * 2.0)
        rad = 265 * pulse
        for rr in (190, 285, 385, 480):
            rrp = int(rr * pulse)
            d.ellipse((cx - rrp, cy - rrp, cx + rrp, cy + rrp), outline=(14, 78, 118), width=2)

        a1, a2, a3 = phase, phase, phase * 2.0
        c1, s1, c2, s2, c3, s3 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2), math.cos(a3), math.sin(a3)
        proj = []
        for v in verts:
            x, y, z, w4 = v
            x, w4 = x * c1 - w4 * s1, x * s1 + w4 * c1
            y, z = y * c2 - z * s2, y * s2 + z * c2
            x, z = x * c3 - z * s3, x * s3 + z * c3
            f4 = 2.75 / (2.75 - w4)
            x, y, z = x * f4, y * f4, z * f4
            f3 = 3.15 / (3.15 - z)
            proj.append((cx + x * rad * f3, cy + y * rad * f3))

        for ia, ib in edges:
            d.line([proj[ia], proj[ib]], fill=glow_col, width=6)
            d.line([proj[ia], proj[ib]], fill=edge_col, width=3)
        for px, py in proj:
            d.ellipse((px - 8, py - 8, px + 8, py + 8), fill=node_col, outline=(255, 255, 255), width=1)

        d.rounded_rectangle((70, 910, 1850, 1030), radius=16, fill=(6, 18, 36), outline=node_col, width=3)
        d.text((105, 926), f"ORACLE SYSTEMS 4K UHD // {title.upper()[:42]}", fill=(240, 249, 255), font=f_hdr)
        d.text((105, 982), f"{int(base_hz)}Hz BINAURAL RESONANCE  |  4D POLYTOPE MASTER  |  sovereigncore-gateway.onrender.com/catalog", fill=node_col, font=f_sub)
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    rc1 = proc.wait()
    if rc1 != 0 or not os.path.exists(loop_mp4):
        return {"ok": False, "error": f"loop_encode_rc_{rc1}"}

    target_sec = max(60, int(minutes * 60))
    loops = max(1, (target_sec // loop_sec) - 1)
    fade_out_st = max(10, target_sec - 3)
    cmd_mux = [
        ff, "-y", "-loglevel", "error",
        "-stream_loop", str(loops), "-i", loop_mp4,
        "-stream_loop", str(loops), "-i", wav_fp,
        "-t", str(target_sec), "-c:v", "copy",
        "-af", f"afade=t=in:st=0:d=2,afade=t=out:st={fade_out_st}:d=3",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        out_mp4,
    ]
    rc2 = subprocess.run(cmd_mux, timeout=180).returncode
    for tmp in (loop_mp4, wav_fp):
        if os.path.exists(tmp):
            os.remove(tmp)

    if rc2 == 0 and os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 5_000_000:
        mb = round(os.path.getsize(out_mp4) / (1024 * 1024), 2)
        h256 = sha256_file(out_mp4)
        res_s = probe_resolution(out_mp4)
        print(f"[4K MASTER READY] {os.path.basename(out_mp4)} ({mb} MB | {res_s} | {minutes}m | encoder={vcodec} | sha256={h256[:12]})")
        return {"ok": True, "mp4": out_mp4, "thumb": out_thumb, "mb": mb, "resolution": res_s, "encoder": vcodec, "sha256": h256}
    return {"ok": False, "error": f"mux_rc_{rc2}"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int, default=6)
    ap.add_argument("--minutes", type=int, default=10)
    args = ap.parse_args()
    stem = f"Week_{args.week:02d}_Sovereign_Alignment"
    hz = FREQS[(args.week - 1) % len(FREQS)]
    print(render_4k_full_length(
        f"Week {args.week:02d} Sovereign Alignment",
        os.path.join(VAULT_DIR, f"{stem}.mp4"),
        os.path.join(THUMB_DIR, f"{stem}_THUMB.png"),
        minutes=args.minutes, palette_idx=args.week - 1, base_hz=hz,
    ))