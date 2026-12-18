_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import math
import os
import shutil
import sqlite3
import struct
import subprocess
import wave
from datetime import datetime, timezone
import requests
from PIL import Image, ImageDraw, ImageFont
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
LOCK_FP = os.path.join(ROOT, "data", "cdx001_short_published.json")
OUT_MP4 = os.path.join(ROOT, "deliverables", "codex_launch", "CDX001_Launch_Short_20261204.mp4")


def get_font(sz):
    for name in ("arialbd.ttf", "consolab.ttf", "segoeui.ttf"):
        fp = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=sz)
    except TypeError:
        return ImageFont.load_default()


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def make_wav(path, dur=15, sr=22050):
    n = int(dur * sr)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        buf = bytearray()
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.8) * min(1.0, (dur - t) / 0.8)
            pulse = 0.75 + 0.25 * math.sin(2 * math.pi * 2.0 * t)
            v = (0.5 * math.sin(2 * math.pi * 432.0 * t) + 0.3 * math.sin(2 * math.pi * 528.0 * t) + 0.2 * math.sin(2 * math.pi * 108.0 * t)) * env * pulse * 0.45
            buf += struct.pack("<h", int(max(-32767, min(32767, v * 32767))))
        wf.writeframes(buf)


def render_short():
    if os.path.exists(OUT_MP4) and os.path.getsize(OUT_MP4) > 300_000:
        return True
    ff = find_ffmpeg()
    if not ff:
        print("[ERR] ffmpeg missing")
        return False
    wav_fp = OUT_MP4 + ".wav"
    make_wav(wav_fp, dur=15)
    w, h, fps, dur = 1080, 1920, 20, 15
    f_big, f_med, f_sm = get_font(62), get_font(42), get_font(30)
    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]
    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", wav_fp, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", OUT_MP4
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=_NO_WIN_FLAG)
    for fi in range(fps * dur):
        t = fi / fps
        img = Image.new("RGB", (w, h), (3, 7, 18))
        d = ImageDraw.Draw(img)
        cx, cy = w // 2, 920
        pulse = 1.0 + 0.08 * math.sin(t * 3.0)
        rad = 260 * pulse
        for rr in (200, 310, 410):
            rrp = int(rr * pulse)
            d.ellipse((cx - rrp, cy - rrp, cx + rrp, cy + rrp), outline=(14, 116, 144), width=3)
        a1, a2, a3 = t * 0.9, t * 0.55, t * 0.4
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
        for ia, ib in edges:
            d.line([proj[ia], proj[ib]], fill=(56, 189, 248), width=4)
        for px, py in proj:
            d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=(52, 211, 153))

        d.rectangle((60, 140, 1020, 390), fill=(7, 22, 42), outline=(52, 211, 153), width=4)
        d.text((100, 175), "CODEX DROP 001 // LIVE", fill=(52, 211, 153), font=f_big)
        d.text((100, 265), "S.T.F.U.A.M.Y.O.F.B.", fill=(226, 241, 255), font=f_med)
        d.text((100, 325), "1D POINT ANCHOR | CAP 144 | $28", fill=(56, 189, 248), font=f_sm)

        d.rectangle((60, 1480, 1020, 1740), fill=(7, 22, 42), outline=(56, 189, 248), width=4)
        d.text((100, 1515), "FIBONACCI DROP #1 OF 6", fill=(56, 189, 248), font=f_med)
        d.text((100, 1580), "Before observation, every symbol", fill=(226, 241, 255), font=f_sm)
        d.text((100, 1625), "holds infinite states.", fill=(226, 241, 255), font=f_sm)
        d.text((100, 1680), "CLAIM NOW -> LINK IN DESCRIPTION", fill=(52, 211, 153), font=f_sm)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(wav_fp):
        os.remove(wav_fp)
    return rc == 0 and os.path.exists(OUT_MP4) and os.path.getsize(OUT_MP4) > 300_000


def main():
    if os.path.exists(LOCK_FP):
        print("[SKIP] CDX-001 Launch Short already published:", open(LOCK_FP).read().strip())
        return
    if not render_short():
        print("[FAIL] Render failed.")
        return
    print(f"[OK] Rendered CDX-001 Vertical Short ({round(os.path.getsize(OUT_MP4)/(1024*1024), 2)} MB)")

    td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if not creds.valid and creds.refresh_token:
        creds.refresh(Request())
    r_ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "id", "mine": "true"}, headers={"Authorization": f"Bearer {creds.token}"}, timeout=15).json()
    cid = ((r_ch.get("items") or [{}])[0]).get("id")
    if cid != PRIMARY_CH:
        print(f"[ABORT] Token on {cid}, expected {PRIMARY_CH}")
        return

    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": "CODEX DROP 001 LIVE | S.T.F.U.A.M.Y.O.F.B. (Cap 144) #Shorts",
            "description": (
                "Before observation, every symbol holds infinite states.\n\n"
                "CDX-001 [S.T.F.U.A.M.Y.O.F.B.] — 1D // POINT ANCHOR is LIVE now ($28, strictly capped at 144 units).\n\n"
                "Claim directly via 24/7 Live Stripe Checkout:\n"
                "https://sovereigncore-gateway.onrender.com/catalog\n\n"
                "Fibonacci-Mobius Drop #1 of 6 by Oracle Systems LLC.\n"
                "#Shorts #CodexDrop #OracleSystems #SovereignCore #4D"
            ),
            "tags": ["Shorts", "CodexDrop", "OracleSystems", "4D", "SovereignCore", "CDX001"],
            "categoryId": "22",
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(OUT_MP4, mimetype="video/mp4", resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    now = datetime.now(timezone.utc).isoformat()
    json.dump({"video_id": vid, "url": f"https://youtube.com/shorts/{vid}", "published_utc": now}, open(LOCK_FP, "w", encoding="utf-8"), indent=2)
    print(f"[PUBLISHED LIVE] CDX-001 YouTube Short -> https://youtube.com/shorts/{vid}")


if __name__ == "__main__":
    main()