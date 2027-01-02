_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import math
import os
import shutil
import struct
import subprocess
import sys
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
STATE_FP = os.path.join(ROOT, "data", "tarot_shorts_state.json")
OUT_DIR = os.path.join(ROOT, "deliverables", "tarot_shorts")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?cat=merch&src=yt_tarot"

ARCANA = [
    ("0 // THE FOOL", "Leap before the floor appears. New timeline unlocked."),
    ("I // THE MAGICIAN", "Every tool is already on your table. Align thought and action."),
    ("II // THE HIGH PRIESTESS", "Silence reveals what noise hides. Trust the first signal."),
    ("III // THE EMPRESS", "Fertile ground rewards steady creation. Build with abundance."),
    ("IV // THE EMPEROR", "Structure turns vision into an empire that runs without you."),
    ("V // THE HIEROPHANT", "Master the timeless pattern before breaking the mold."),
    ("VI // THE LOVERS", "True alignment requires choosing one frequency fully."),
    ("VII // THE CHARIOT", "Focused momentum bends resistance into forward speed."),
    ("VIII // STRENGTH", "Calm discipline outlasts brute force every single time."),
    ("IX // THE HERMIT", "Step back to see the whole architecture clearly."),
    ("X // WHEEL OF FORTUNE", "Cycles shift fast—position yourself at the center, not the rim."),
    ("XI // JUSTICE", "Precision and integrity compound in your favor."),
    ("XII // THE HANGED MAN", "Invert the angle and the hidden doorway appears."),
    ("XIII // DEATH", "Release expired code so the upgraded build can boot."),
    ("XIV // TEMPERANCE", "Blend patience and fire into unstoppable flow."),
    ("XV // THE DEVIL", "Spot the invisible loop and step cleanly outside it."),
    ("XVI // THE TOWER", "False walls collapse to clear space for sovereign foundations."),
    ("XVII // THE STAR", "Your signal is locked on the horizon. Keep walking."),
    ("XVIII // THE MOON", "Navigate the mist by intuition, not fear."),
    ("XIX // THE SUN", "Clarity, warmth, and visible harvest arrive in full daylight."),
    ("XX // JUDGEMENT", "Answer the higher call—past chapters are settled."),
    ("XXI // THE WORLD", "The loop completes at a higher octave. Cycle mastered."),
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
            v = (0.50 * math.sin(2 * math.pi * 432.0 * t) + 0.30 * math.sin(2 * math.pi * 528.0 * t) + 0.20 * math.sin(2 * math.pi * 639.0 * t)) * env * 0.42
            buf += struct.pack("<h", int(max(-32767, min(32767, v * 32767))))
        wf.writeframes(buf)


def render_tarot_short(card_title: str, insight: str, out_mp4: str) -> bool:
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    ff = find_ffmpeg()
    if not ff:
        return False
    wav_fp = out_mp4 + ".wav"
    make_wav(wav_fp, dur=15)
    w, h, fps, dur = 1080, 1920, 20, 15
    f_big, f_med, f_sm = get_font(56), get_font(38), get_font(30)
    verts = [[((i >> b) & 1) * 2 - 1 for b in range(4)] for i in range(16)]
    edges = [(i, i | (1 << b)) for i in range(16) for b in range(4) if not (i & (1 << b))]
    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-i", wav_fp, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=_NO_WIN_FLAG)
    words = insight.split()
    mid = max(1, len(words) // 2)
    line1, line2 = " ".join(words[:mid]), " ".join(words[mid:])

    for fi in range(fps * dur):
        t = fi / fps
        img = Image.new("RGB", (w, h), (10, 6, 24))
        d = ImageDraw.Draw(img)
        cx, cy = w // 2, 920
        pulse = 1.0 + 0.07 * math.sin(t * 2.6)
        rad = 250 * pulse
        for rr in (190, 300, 405):
            rrp = int(rr * pulse)
            d.ellipse((cx - rrp, cy - rrp, cx + rrp, cy + rrp), outline=(109, 40, 217), width=3)
        a1, a2, a3 = t * 0.75, t * 0.45, t * 0.35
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
            d.line([proj[ia], proj[ib]], fill=(192, 132, 252), width=4)
        for px, py in proj:
            d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=(250, 204, 21))

        d.rectangle((60, 140, 1020, 380), fill=(20, 10, 44), outline=(250, 204, 21), width=4)
        d.text((95, 175), "ORACLE TAROT TRANSMISSION", fill=(250, 204, 21), font=f_med)
        d.text((95, 250), card_title, fill=(243, 232, 255), font=f_big)

        d.rectangle((60, 1465, 1020, 1755), fill=(20, 10, 44), outline=(192, 132, 252), width=4)
        d.text((95, 1500), line1, fill=(243, 232, 255), font=f_sm)
        d.text((95, 1550), line2, fill=(243, 232, 255), font=f_sm)
        d.text((95, 1625), "Stay in the light and you'll be alright.", fill=(250, 204, 21), font=f_med)
        d.text((95, 1690), "ORACLE SYSTEMS CATALOG -> LINK IN BIO", fill=(52, 211, 153), font=f_sm)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(wav_fp):
        os.remove(wav_fp)
    return rc == 0 and os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 300_000


def main():
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {"index": 0, "published": []}
    idx = int(state.get("index", 0)) % len(ARCANA)
    card_title, insight = ARCANA[idx]

    if "--preview" in sys.argv:
        out_mp4 = os.path.join(OUT_DIR, "Tarot_Preview_Test.mp4")
        ok = render_tarot_short(card_title, insight, out_mp4)
        mb = round(os.path.getsize(out_mp4) / (1024 * 1024), 2) if ok else 0
        print(f"[TAROT PREVIEW] ok={ok} | Card='{card_title}' | File={out_mp4} ({mb} MB)")
        return

    today = datetime.now().strftime("%Y%m%d")
    out_mp4 = os.path.join(OUT_DIR, f"Tarot_Card_{idx:02d}_{today}.mp4")
    if not render_tarot_short(card_title, insight, out_mp4):
        print("[FAIL] Tarot render failed")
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

    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": f"Oracle Tarot Pull: {card_title} | 432Hz Alignment #Shorts",
            "description": (
                f"{card_title}\n{insight}\n\n"
                "Stay in the light and you'll be alright.\n\n"
                f"Oracle Systems Merch, Codex Drops & 4D Vault: {CATALOG_URL}\n"
                "#Shorts #Tarot #OracleSystems #432Hz #Metaphysical"
            ),
            "tags": ["Shorts", "Tarot", "OracleSystems", "432Hz", "Spirituality"],
            "categoryId": "22",
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(out_mp4, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    state["index"] = (idx + 1) % len(ARCANA)
    state.setdefault("published", []).append({"card": card_title, "video_id": vid, "url": f"https://youtube.com/shorts/{vid}", "published_utc": datetime.now(timezone.utc).isoformat()})
    json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[PUBLISHED TAROT] {card_title} -> https://youtube.com/shorts/{vid}")


if __name__ == "__main__":
    main()