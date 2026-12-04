import json
import os
import sys
from datetime import datetime, timezone
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
SECRET_FP = os.path.join(ROOT, "config", "youtube_client_secret.json")
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
STATE_FP = os.path.join(ROOT, "data", "youtube_vault_published_v2.json")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def get_channel_id(access_token):
    r = requests.get(
        "https://www.googleapis.com/youtube/v3/channels",
        params={"part": "snippet,statistics", "mine": "true"},
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=15,
    )
    if r.status_code != 200:
        return None, None
    items = r.json().get("items") or []
    if not items:
        return None, None
    return items[0].get("id"), (items[0].get("snippet") or {}).get("title")


def load_or_auth_primary():
    if os.path.exists(TOKEN_FP):
        try:
            td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
            creds = Credentials(
                token=td.get("token"),
                refresh_token=td.get("refresh_token"),
                token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                client_id=td.get("client_id"),
                client_secret=td.get("client_secret"),
                scopes=td.get("scopes") or SCOPES,
            )
            if not creds.valid and creds.refresh_token:
                creds.refresh(Request())
            cid, title = get_channel_id(creds.token)
            if cid == PRIMARY_CH:
                print(f"[LOCKED] Existing token verified on PRIMARY channel: {cid} ({title})")
                return creds
            print(f"[INFO] Current token is on {cid}, not primary {PRIMARY_CH}. Launching OAuth for primary channel...")
        except Exception as ex:
            print(f"[INFO] Refresh failed ({ex}); launching OAuth...")

    creds = InstalledAppFlow.from_client_secrets_file(SECRET_FP, scopes=SCOPES).run_local_server(
        port=0, open_browser=True, prompt="consent"
    )
    cid, title = get_channel_id(creds.token)
    if cid != PRIMARY_CH:
        print(f"[ABORT] Signed into {cid} ({title}), NOT {PRIMARY_CH}. Refusing to overwrite token. Re-run and select the primary channel.")
        sys.exit(1)

    payload = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri or "https://oauth2.googleapis.com/token",
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes or SCOPES),
        "locked_channel_id": cid,
    }
    json.dump(payload, open(TOKEN_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[OK] Locked primary YouTube OAuth -> {cid} ({title})")
    return creds


def main():
    creds = load_or_auth_primary()
    yt = build("youtube", "v3", credentials=creds)
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {"uploaded": {}}
    uploaded = state.setdefault("uploaded", {})

    mp4s = [f for f in sorted(os.listdir(VAULT_DIR)) if f.lower().endswith(".mp4") and os.path.getsize(os.path.join(VAULT_DIR, f)) > 500_000]
    print(f"[VAULT] Ready valid MP4s: {len(mp4s)} -> {mp4s}")

    for fn in mp4s:
        if fn in uploaded:
            print(f"  [SKIP] Already published: {fn} -> https://youtu.be/{uploaded[fn]['video_id']}")
            continue
        fp = os.path.join(VAULT_DIR, fn)
        stem = os.path.splitext(fn)[0]
        pretty = stem.replace("_", " ")
        title = f"{pretty} | 4D/5D Sovereign Transmission (Oracle Systems)"[:98]
        desc = (
            f"{pretty} — Full 4D/5D Geometric Transmission by Oracle Systems LLC.\n\n"
            "Explore Live 121-Stream AI, 4D Media & Codex Catalog:\n"
            "https://sovereigncore-gateway.onrender.com/catalog\n\n"
            "Custom 4D/5D Production Stacks & B2B Inquiries: Toomer1980@gmail.com\n"
            "#OracleSystems #4D #5D #SacredGeometry #SovereignCore"
        )
        body = {
            "snippet": {"title": title, "description": desc, "tags": ["Oracle Systems", "4D", "5D", "Sacred Geometry", "Tarot", "SovereignCore"], "categoryId": "22"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        print(f"  [UPLOADING] {fn} ({round(os.path.getsize(fp)/(1024*1024), 2)} MB)...")
        media = MediaFileUpload(fp, mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        vid = resp["id"]
        thumb_ok = False
        thumb_fp = os.path.join(THUMB_DIR, f"{stem}_THUMB.png")
        if os.path.exists(thumb_fp):
            try:
                yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb_fp, mimetype="image/png")).execute()
                thumb_ok = True
            except Exception as tex:
                print(f"    [THUMB WARN] {str(tex)[:140]}")
        uploaded[fn] = {"video_id": vid, "url": f"https://youtu.be/{vid}", "thumb_set": thumb_ok, "published_utc": datetime.now(timezone.utc).isoformat()}
        json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
        print(f"  [PUBLISHED] https://youtu.be/{vid} | Thumb={thumb_ok}")

    print(f"[DONE] Vault published count: {len(uploaded)}/{len(mp4s)}")


if __name__ == "__main__":
    main()