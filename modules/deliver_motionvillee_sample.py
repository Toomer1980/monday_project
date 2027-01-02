import base64
import json
import os
import sqlite3
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
SAMPLE_MP4 = os.path.join(ROOT, "deliverables", "agency_samples", "Sample_Motionvillee_1080p.mp4")
LOCK_FP = os.path.join(ROOT, "data", "motionvillee_sample_delivered.json")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog"
TO_ADDR = "hello@motionvillee.com"


def load_refreshed(fp: str) -> Credentials:
    td = json.load(open(fp, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        json.dump(td, open(fp, "w", encoding="utf-8", newline="\n"), indent=2)
    return c


def main():
    if os.path.exists(LOCK_FP):
        print("[SKIP] Motionvillee unlisted sample already delivered:", open(LOCK_FP).read().strip())
        return
    if not os.path.exists(SAMPLE_MP4):
        print("[ERR] Sample_Motionvillee_1080p.mp4 missing")
        return

    yt_creds = load_refreshed(YT_TOK)
    cid = ((requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "id", "mine": "true"}, headers={"Authorization": f"Bearer {yt_creds.token}"}, timeout=15).json().get("items") or [{}])[0]).get("id")
    if cid != PRIMARY_CH:
        print(f"[ABORT] YouTube token on {cid}, expected {PRIMARY_CH}")
        return

    yt = build("youtube", "v3", credentials=yt_creds)
    body = {
        "snippet": {
            "title": "Motionvillee // Custom 4D Polytope & 432Hz VFX Preview (Oracle Systems LLC)",
            "description": f"Private custom 4D/5D studio sample prepared for Motionvillee.\n\nFull 24/7 Live Production Portal: {CATALOG_URL}\nContact: Toomer1980@gmail.com",
            "categoryId": "22",
        },
        "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(SAMPLE_MP4, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    preview_url = f"https://youtu.be/{vid}"
    print(f"  [UNLISTED UPLOADED] Motionvillee Sample -> {preview_url}")

    gm_creds = load_refreshed(GM_TOK)
    email_body = (
        "Hi Motionvillee team,\n\n"
        "I went ahead and rendered a quick 15-second 4D polytope + harmonic sample reel tailored for your team to preview:\n"
        f"{preview_url}\n\n"
        "We deliver these natively in 4K 60fps (or as a full turnkey pipeline for $1,500) via our live portal:\n"
        f"{CATALOG_URL}\n\n"
        "Let me know if you'd like to test this on an upcoming client reel.\n\n"
        "Best,\nThomas Toomer\nOracle Systems LLC"
    )
    msg = MIMEText(email_body, "plain", "utf-8")
    msg["To"] = TO_ADDR
    msg["Subject"] = "Custom 15s 4D VFX Sample Preview for Motionvillee"
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": f"Bearer {gm_creds.token}", "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=20,
    )
    if r.status_code == 200:
        mid = r.json().get("id")
        now_iso = datetime.now(timezone.utc).isoformat()
        json.dump({"to": TO_ADDR, "video_id": vid, "preview_url": preview_url, "gmail_id": mid, "sent_utc": now_iso}, open(LOCK_FP, "w", encoding="utf-8", newline="\n"), indent=2)
        if os.path.exists(CRM_DB):
            with sqlite3.connect(CRM_DB) as con:
                con.execute("UPDATE prospects SET followup_count = COALESCE(followup_count,0)+1, last_contacted_utc=?, updated_utc=? WHERE lower(company) LIKE '%motionvillee%'", (now_iso, now_iso))
        print(f"  [SENT LIVE] Motionvillee sample email ({TO_ADDR}) -> Gmail ID={mid}")
    else:
        print(f"  [FAIL] Gmail HTTP {r.status_code}: {r.text[:160]}")


if __name__ == "__main__":
    main()