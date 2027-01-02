_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)

# YT_RESUMABLE_RETRY_HELPER
def _resumable_upload_with_retry(req, max_retries=10):
    import socket, time
    socket.setdefaulttimeout(180)
    resp = None
    retries = 0
    while resp is None:
        try:
            status, resp = req.next_chunk(num_retries=5)
            retries = 0
            if status:
                print(f'  Upload progress: {int(status.progress() * 100)}%')
        except Exception as ex:
            retries += 1
            if retries > max_retries:
                raise
            wait = min(60, 5 * retries)
            print(f'  [YT RETRY {retries}/{max_retries}] {type(ex).__name__}: waiting {wait}s before resuming chunk...')
            time.sleep(wait)
    return resp

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave
from datetime import datetime, timezone
import requests
from PIL import Image, ImageDraw
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
STATE_FP = os.path.join(ROOT, "data", "weekly_vault_autopublish_state.json")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=yt_vault"

FREQS = [432.0, 528.0, 639.0, 741.0, 852.0]
PALETTES = [
    ((3, 9, 22), (56, 189, 248), (52, 211, 153)),
    ((10, 6, 26), (167, 139, 250), (56, 189, 248)),
    ((4, 18, 22), (45, 212, 191), (250, 204, 21)),
    ((18, 8, 20), (244, 114, 182), (56, 189, 248)),
]


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def next_week_number(state: dict) -> int:
    highest = 5
    if os.path.isdir(VAULT_DIR):
        for fn in os.listdir(VAULT_DIR):
            m = re.match(r"Week_(\d+)_", fn, re.I)
            if m:
                highest = max(highest, int(m.group(1)))
    for k in state.keys():
        m = re.match(r"Week_(\d+)", k, re.I)
        if m:
            highest = max(highest, int(m.group(1)))
    return min(52, highest + 1)


def make_harmonic_wav(wav_path: str, base_hz: float, dur_sec: int = 30, sr: int = 22050):
    n = int(dur_sec * sr)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        buf = bytearray()
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 1.5) * min(1.0, (dur_sec - t) / 1.5)
            val = (
                0.55 * math.sin(2 * math.pi * base_hz * t)
                + 0.25 * math.sin(2 * math.pi * (base_hz * 1.25) * t)
                + 0.20 * math.sin(2 * math.pi * (base_hz * 0.5) * t)
            ) * env * 0.44
            buf += struct.pack("<h", int(max(-32767, min(32767, val * 32767))))
        wf.writeframes(buf)


def render_week(wk: int):
    # PRE_RENDERED_4K_REUSE
    _stem = f"Week_{wk:02d}_Sovereign_Alignment"
    _mp4 = os.path.join(VAULT_DIR, f"{_stem}.mp4")
    _th = os.path.join(THUMB_DIR, f"{_stem}_THUMB.png")
    _hz = FREQS[(wk - 1) % len(FREQS)]
    if os.path.exists(_mp4) and os.path.getsize(_mp4) > 5_000_000 and os.path.exists(_th):
        return _mp4, _th, _hz
    os.makedirs(VAULT_DIR, exist_ok=True)
    os.makedirs(THUMB_DIR, exist_ok=True)
    stem = f"Week_{wk:02d}_Sovereign_Alignment"
    mp4_fp = os.path.join(VAULT_DIR, f"{stem}.mp4")
    thumb_fp = os.path.join(THUMB_DIR, f"{stem}_THUMB.png")
    hz = FREQS[(wk - 1) % len(FREQS)]
    bg, edge_col, node_col = PALETTES[(wk - 1) % len(PALETTES)]

    img = Image.new("RGB", (1280, 720), bg)
    d = ImageDraw.Draw(img)
    for r in range(70, 420, 45):
        d.ellipse((640 - r, 360 - r, 640 + r, 360 + r), outline=(14, 116, 144), width=2)
    d.rectangle((420, 140, 860, 560), outline=edge_col, width=4)
    d.rectangle((495, 215, 785, 485), outline=node_col, width=3)
    for a, b in (((420, 140), (495, 215)), ((860, 140), (785, 215)), ((420, 560), (495, 485)), ((860, 560), (785, 485))):
        d.line([a, b], fill=edge_col, width=3)
    d.rectangle((60, 585, 1220, 675), fill=(7, 25, 45), outline=node_col, width=3)
    d.text((95, 618), f"ORACLE SYSTEMS 4D/5D // WEEK {wk:02d} SOVEREIGN ALIGNMENT ({int(hz)}Hz)", fill=(226, 241, 255))
    img.save(thumb_fp, "PNG")

    ff = find_ffmpeg()
    if not ff:
        return None, thumb_fp, hz
    wav_fp = os.path.join(VAULT_DIR, f"_wk{wk:02d}.wav")
    make_harmonic_wav(wav_fp, hz, dur_sec=30)

    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]
    w, h, fps, dur = 1280, 720, 20, 30
    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", wav_fp, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", mp4_fp,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=_NO_WIN_FLAG)
    spd = 0.55 + (wk % 5) * 0.08
    for fi in range(fps * dur):
        t = fi / fps
        frame = Image.new("RGB", (w, h), bg)
        dr = ImageDraw.Draw(frame)
        cx, cy = w // 2, h // 2
        pulse = 1.0 + 0.06 * math.sin(t * 2.4)
        rad = 190 * pulse
        for rr in (150, 230, 310):
            rrp = int(rr * pulse)
            dr.ellipse((cx - rrp, cy - rrp, cx + rrp, cy + rrp), outline=(14, 90, 128), width=2)
        a1, a2, a3 = t * spd, t * (spd * 0.65), t * 0.35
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
            dr.line([proj[ia], proj[ib]], fill=edge_col, width=3)
        for px, py in proj:
            dr.ellipse((px - 5, py - 5, px + 5, py + 5), fill=node_col)
        dr.rectangle((40, 620, 1240, 690), fill=(6, 20, 38), outline=node_col, width=2)
        dr.text((70, 646), f"ORACLE SYSTEMS LLC // WEEK {wk:02d} SOVEREIGN ALIGNMENT 4D ({int(hz)}Hz)", fill=(226, 241, 255))
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(wav_fp):
        os.remove(wav_fp)
    return (mp4_fp if rc == 0 and os.path.exists(mp4_fp) and os.path.getsize(mp4_fp) > 500_000 else None), thumb_fp, hz


def main():
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    wk = next_week_number(state)
    hz = FREQS[(wk - 1) % len(FREQS)]
    if "--status" in sys.argv:
        print(f"[WEEKLY VAULT STATUS] Ready | Next Auto-Episode: Week_{wk:02d} ({int(hz)}Hz) | FFmpeg={'OK' if find_ffmpeg() else 'MISSING'} | PrimaryTarget={PRIMARY_CH}")
        return

    td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOKEN_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    cid = ((requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "id", "mine": "true"}, headers={"Authorization": f"Bearer {creds.token}"}, timeout=15).json().get("items") or [{}])[0]).get("id")
    if cid != PRIMARY_CH:
        print(f"[ABORT] Token channel {cid} != {PRIMARY_CH}")
        return

    mp4_fp, thumb_fp, hz = render_week(wk)
    if not mp4_fp:
        print("[FAIL] Weekly 4D render failed.")
        return

    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": f"Week {wk:02d} Sovereign Alignment | 4D Hypercube & {int(hz)}Hz Harmonic Transmission",
            "description": (
                f"Oracle Systems LLC 52-Week Sovereign Vault — Episode {wk:02d} ({int(hz)}Hz Harmonic Resonance).\n\n"
                "Explore our 24/7 Live 116-SKU AI, 4D Media & Codex Storefront:\n"
                f"{CATALOG_URL}\n\n"
                "B2B & Custom 4D Production Inquiries: Toomer1980@gmail.com\n"
                "#OracleSystems #4D #SovereignCore #432Hz #528Hz"
            ),
            "tags": ["OracleSystems", "4D", "SovereignCore", f"{int(hz)}Hz", "Tesseract"],
            "categoryId": "22",
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(mp4_fp, mimetype="video/mp4", resumable=True))
    resp = _resumable_upload_with_retry(req)
    vid = resp["id"]
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb_fp, mimetype="image/png")).execute()
    except Exception:
        pass

    state[f"Week_{wk:02d}"] = {"video_id": vid, "url": f"https://youtu.be/{vid}", "hz": int(hz), "published_utc": datetime.now(timezone.utc).isoformat()}
    json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[PUBLISHED WEEKLY] Week_{wk:02d} -> https://youtu.be/{vid}")


if __name__ == "__main__":
    main()