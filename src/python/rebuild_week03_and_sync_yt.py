_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import math
import os
import shutil
import sqlite3
import struct
import subprocess
import sys
import wave
from datetime import datetime, timezone
import requests
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
WK3_MP4 = os.path.join(VAULT_DIR, "Week_03_Sovereign_Alignment.mp4")
WK3_THUMB = os.path.join(THUMB_DIR, "Week_03_Sovereign_Alignment_THUMB.png")
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog"


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def make_432hz_wav(wav_path, dur_sec=30, sr=22050):
    n = int(dur_sec * sr)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 1.5) * min(1.0, (dur_sec - t) / 1.5)
            val = (
                0.55 * math.sin(2 * math.pi * 432.0 * t)
                + 0.25 * math.sin(2 * math.pi * 528.0 * t)
                + 0.20 * math.sin(2 * math.pi * 216.0 * t)
            ) * env * 0.45
            frames += struct.pack("<h", int(max(-32767, min(32767, val * 32767))))
        wf.writeframes(frames)


def build_week03_mp4():
    os.makedirs(VAULT_DIR, exist_ok=True)
    os.makedirs(THUMB_DIR, exist_ok=True)

    # Always ensure thumbnail exists
    if not os.path.exists(WK3_THUMB):
        img = Image.new("RGB", (1280, 720), (3, 9, 22))
        d = ImageDraw.Draw(img)
        for r in range(70, 420, 45):
            d.ellipse((640 - r, 360 - r, 640 + r, 360 + r), outline=(14, 116, 144), width=2)
        d.rectangle((420, 140, 860, 560), outline=(56, 189, 248), width=4)
        d.rectangle((495, 215, 785, 485), outline=(52, 211, 153), width=3)
        for a, b in (((420, 140), (495, 215)), ((860, 140), (785, 215)), ((420, 560), (495, 485)), ((860, 560), (785, 485))):
            d.line([a, b], fill=(125, 211, 252), width=3)
        d.rectangle((60, 585, 1220, 675), fill=(7, 25, 45), outline=(52, 211, 153), width=3)
        d.text((95, 618), "ORACLE SYSTEMS 4D/5D // WEEK 03 SOVEREIGN ALIGNMENT", fill=(226, 241, 255))
        img.save(WK3_THUMB, "PNG")

    if os.path.exists(WK3_MP4) and os.path.getsize(WK3_MP4) > 500_000:
        print(f"[SKIP] Valid Week_03 already exists ({round(os.path.getsize(WK3_MP4)/(1024*1024), 2)} MB)")
        return True

    ff = find_ffmpeg()
    if not ff:
        print("[WARN] ffmpeg not found on PATH or imageio_ffmpeg; cannot render Week_03 MP4.")
        return False

    wav_tmp = os.path.join(VAULT_DIR, "_wk3_432hz.wav")
    make_432hz_wav(wav_tmp, dur_sec=30)

    # 4D Hypercube vertices & edges
    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]
    w, h, fps, dur = 1280, 720, 20, 30
    total_frames = fps * dur

    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", wav_tmp,
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest",
        WK3_MP4,
    ]
    print(f"[RENDER] Building Week_03_Sovereign_Alignment.mp4 (4D Tesseract + 432Hz, {total_frames} frames)...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=_NO_WIN_FLAG)
    for fidx in range(total_frames):
        t = fidx / fps
        img = Image.new("RGB", (w, h), (3, 9, 22))
        d = ImageDraw.Draw(img)
        cx, cy = w // 2, h // 2
        pulse = 1.0 + 0.06 * math.sin(t * 2.5)
        rad = 190 * pulse
        for rr in (150, 230, 310):
            rrp = int(rr * pulse)
            d.ellipse((cx - rrp, cy - rrp, cx + rrp, cy + rrp), outline=(14, 90, 128), width=2)

        proj = []
        a1, a2, a3 = t * 0.7, t * 0.45, t * 0.35
        c1, s1, c2, s2, c3, s3 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2), math.cos(a3), math.sin(a3)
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
            d.line([proj[ia], proj[ib]], fill=(56, 189, 248), width=3)
        for px, py in proj:
            d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(52, 211, 153))

        d.rectangle((40, 620, 1240, 690), fill=(6, 20, 38), outline=(52, 211, 153), width=2)
        d.text((70, 646), "ORACLE SYSTEMS LLC // WEEK 03 SOVEREIGN ALIGNMENT 4D TRANSMISSION (432Hz)", fill=(226, 241, 255))
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(wav_tmp):
        os.remove(wav_tmp)
    ok = rc == 0 and os.path.exists(WK3_MP4) and os.path.getsize(WK3_MP4) > 500_000
    print(f"[RENDER] Result rc={rc} | Size={round(os.path.getsize(WK3_MP4)/(1024*1024), 2) if os.path.exists(WK3_MP4) else 0} MB")
    return ok


def upgrade_channel_descriptions():
    if not os.path.exists(TOKEN_FP):
        return 0
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if not creds.valid and creds.refresh_token:
        creds.refresh(Request())

    yt = build("youtube", "v3", credentials=creds)
    ch = yt.channels().list(part="contentDetails", mine=True).execute()
    uploads_pl = (((ch.get("items") or [{}])[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads_pl:
        return 0

    pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=25).execute().get("items") or []
    vids = [it["contentDetails"]["videoId"] for it in pl_items if it.get("contentDetails", {}).get("videoId")]
    if not vids:
        return 0

    vresp = yt.videos().list(part="snippet", id=",".join(vids)).execute().get("items") or []
    updated = 0
    footer = (
        "\n\n---\n"
        "Explore Oracle Systems LLC 24/7 Live 121-Stream AI, 4D Media & Codex Catalog:\n"
        f"{CATALOG_URL}\n"
        "B2B & Custom 4D Production Inquiries: Toomer1980@gmail.com"
    )
    for v in vresp:
        sn = v.get("snippet") or {}
        desc = sn.get("description") or ""
        if CATALOG_URL in desc:
            continue
        sn["description"] = (desc.strip() + footer)[:4900]
        try:
            yt.videos().update(part="snippet", body={"id": v["id"], "snippet": {
                "title": sn.get("title", "Oracle Systems 4D Transmission"),
                "description": sn["description"],
                "categoryId": sn.get("categoryId", "22"),
                "tags": sn.get("tags", ["Oracle Systems", "4D", "5D", "SovereignCore"]),
            }}).execute()
            updated += 1
        except Exception as ex:
            print(f"  [DESC WARN] {v['id']}: {str(ex)[:110]}")
    print(f"[YOUTUBE SYNC] Audited {len(vresp)} channel videos | Upgraded {updated} older descriptions with live Render link.")
    return updated


if __name__ == "__main__":
    ok = build_week03_mp4()
    if ok:
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "youtube_vault_publisher.py")], cwd=ROOT)
    upgrade_channel_descriptions()