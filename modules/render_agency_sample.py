_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import argparse
import math
import os
import re
import shutil
import struct
import subprocess
import wave
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "deliverables", "agency_samples")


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


def make_wav(path: str, dur: int = 15, sr: int = 22050):
    n = int(dur * sr)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        buf = bytearray()
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.8) * min(1.0, (dur - t) / 0.8)
            pulse = 0.8 + 0.2 * math.sin(2 * math.pi * 1.5 * t)
            val = (
                0.52 * math.sin(2 * math.pi * 432.0 * t)
                + 0.28 * math.sin(2 * math.pi * 528.0 * t)
                + 0.20 * math.sin(2 * math.pi * 216.0 * t)
            ) * env * pulse * 0.44
            buf += struct.pack("<h", int(max(-32767, min(32767, val * 32767))))
        wf.writeframes(buf)


def render_agency_sample(agency_name: str, res: str = "1080p", dur: int = 15):
    os.makedirs(OUT_DIR, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9]+", "_", agency_name).strip("_") or "Agency"
    out_mp4 = os.path.join(OUT_DIR, f"Sample_{safe}_{res}.mp4")
    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 300_000:
        print(f"[SKIP] Sample already ready: {out_mp4} ({round(os.path.getsize(out_mp4)/(1024*1024), 2)} MB)")
        return out_mp4

    ff = find_ffmpeg()
    if not ff:
        print("[ERR] ffmpeg missing")
        return None

    w, h = (3840, 2160) if res.lower() == "4k" else (1920, 1080)
    sc = w / 1920.0
    fps = 24
    wav_fp = out_mp4 + ".wav"
    make_wav(wav_fp, dur=dur)

    f_hdr = get_font(int(44 * sc))
    f_sub = get_font(int(28 * sc))
    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]

    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", wav_fp, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=_NO_WIN_FLAG)
    for fi in range(fps * dur):
        t = fi / fps
        img = Image.new("RGB", (w, h), (3, 8, 20))
        d = ImageDraw.Draw(img)
        cx, cy = w // 2, int(h * 0.47)
        pulse = 1.0 + 0.07 * math.sin(t * 2.8)
        rad = 260 * sc * pulse
        for rr in (200, 310, 420):
            rrp = int(rr * sc * pulse)
            d.ellipse((cx - rrp, cy - rrp, cx + rrp, cy + rrp), outline=(14, 116, 144), width=max(2, int(3 * sc)))

        a1, a2, a3 = t * 0.85, t * 0.52, t * 0.38
        c1, s1, c2, s2, c3, s3 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2), math.cos(a3), math.sin(a3)
        proj = []
        for v in verts:
            x, y, z, w4 = v
            x, w4 = x * c1 - w4 * s1, x * s1 + w4 * c1
            y, z = y * c2 - z * s2, y * s2 + z * c2
            x, z = x * c3 - z * s3, x * s3 + z * c3
            f4 = 2.8 / (2.8 - w4)
            x, y, z = x * f4, y * f4, z * f4
            f3 = 3.2 / (3.2 - z)
            proj.append((cx + x * rad * f3, cy + y * rad * f3))

        lw = max(3, int(4 * sc))
        nr = max(5, int(7 * sc))
        for ia, ib in edges:
            d.line([proj[ia], proj[ib]], fill=(56, 189, 248), width=lw)
        for px, py in proj:
            d.ellipse((px - nr, py - nr, px + nr, py + nr), fill=(52, 211, 153))

        bx1, by1, bx2, by2 = int(80 * sc), int(890 * sc), int(1840 * sc), int(1025 * sc)
        d.rectangle((bx1, by1, bx2, by2), fill=(7, 22, 42), outline=(52, 211, 153), width=max(2, int(3 * sc)))
        d.text((int(115 * sc), int(910 * sc)), f"CUSTOM 4D VFX SAMPLE // {agency_name.upper()}", fill=(52, 211, 153), font=f_hdr)
        d.text((int(115 * sc), int(968 * sc)), "ORACLE SYSTEMS LLC  |  4D POLYTOPE + 432Hz/528Hz PIPELINE  |  sovereigncore-gateway.onrender.com/catalog", fill=(226, 241, 255), font=f_sub)
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(wav_fp):
        os.remove(wav_fp)
    if rc == 0 and os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 300_000:
        mb = round(os.path.getsize(out_mp4) / (1024 * 1024), 2)
        print(f"[SAMPLE READY] {out_mp4} ({mb} MB, {w}x{h} @ {fps}fps)")
        return out_mp4
    print(f"[FAIL] Render failed rc={rc}")
    return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("agency", help="Agency name to brand on sample")
    ap.add_argument("--res", default="1080p", choices=["1080p", "4k"])
    ap.add_argument("--sec", type=int, default=15)
    args = ap.parse_args()
    render_agency_sample(args.agency, res=args.res, dur=args.sec)