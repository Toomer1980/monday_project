import json
import os
import sys
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
BURST_LOG = os.path.join(ROOT, "data", "yt_upgraded_burst_log.json")
DAILY_LOG = os.path.join(ROOT, "data", "daily_viral_shorts_log.json")
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"

WAVE2_QUEUE = [
    {
        "key": "Codex_Viral_CDX-004.mp4",
        "file": os.path.join(VIRAL_DIR, "Codex_Viral_CDX-004.mp4"),
        "thumb": "",
        "title": "Only 610 Will Ever Exist // 4D Volumetric Drop CDX-004 #Shorts",
        "desc": f"Travels through time at the speed of recognition.\n\nClaim CDX-004 ($34, Cap 610): {BASE_CAT}?sku=CDX-004&src=yt_wave2\nInstant $49 4D Pack: {BASE_CAT}?cat=core&src=yt_wave2\n#Shorts #4DArt #SacredGeometry #Fibonacci #OracleSystems",
        "tags": ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "OracleSystems"],
    },
    {
        "key": "Codex_Viral_CDX-005.mp4",
        "file": os.path.join(VIRAL_DIR, "Codex_Viral_CDX-005.mp4"),
        "thumb": "",
        "title": "Mobius Signal Inverted // Collector Drop CDX-005 (Cap 987) #Shorts",
        "desc": f"Inverting surface and meaning on one continuous edge.\n\nClaim CDX-005 ($39, Cap 987): {BASE_CAT}?sku=CDX-005&src=yt_wave2\n#Shorts #Mobius #4DArt #SacredGeometry #OracleSystems",
        "tags": ["Shorts", "Mobius", "4DArt", "SacredGeometry", "OracleSystems"],
    },
    {
        "key": "Codex_Viral_CDX-006.mp4",
        "file": os.path.join(VIRAL_DIR, "Codex_Viral_CDX-006.mp4"),
        "thumb": "",
        "title": "FINAL APEX DROP // CDX-006 4D Volumetric Collector Edition #Shorts",
        "desc": f"Where the observer creates the code and resets the loop.\n\nClaim CDX-006 ($47, Cap 1597): {BASE_CAT}?sku=CDX-006&src=yt_wave2\n#Shorts #4DArt #Fibonacci #Streetwear #OracleSystems",
        "tags": ["Shorts", "4DArt", "Fibonacci", "Streetwear", "OracleSystems"],
    },
    {
        "key": "Tarot_Viral_02.mp4",
        "file": os.path.join(VIRAL_DIR, "Tarot_Viral_02.mp4"),
        "thumb": "",
        "title": "SILENT SHIFT // II HIGH PRIESTESS 432Hz 4D Reading #Shorts",
        "desc": f"Trust the pattern you noticed twice today.\n\nCollector Drops & 432Hz Packs: {BASE_CAT}?cat=merch&src=yt_wave2\n#Shorts #Tarot #432Hz #4DArt #OracleSystems",
        "tags": ["Shorts", "Tarot", "432Hz", "4DArt", "OracleSystems"],
    },
    {
        "key": "Week_08_Sovereign_Alignment.mp4",
        "file": os.path.join(VAULT_DIR, "Week_08_Sovereign_Alignment.mp4"),
        "thumb": os.path.join(THUMB_DIR, "Week_08_Sovereign_Alignment_THUMB.png"),
        "title": "4K UHD Volumetric 4D Tesseract // Week 08 Sovereign Alignment (639Hz)",
        "desc": f"Native 3840x2160 4K volumetric 4D render + 639Hz harmonic resonance.\n\n$49 Visual Pack: {BASE_CAT}?cat=core&src=yt_wk08\n$499 Agency VFX Pack: {BASE_CAT}?sku=animation_studio_4d_pack&src=yt_wk08\n#4K #4DArt #639Hz #SacredGeometry #VFX #OracleSystems",
        "tags": ["4K", "4DArt", "639Hz", "SacredGeometry", "VFX", "OracleSystems"],
    },
]


def main():
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    yt = build("youtube", "v3", credentials=creds)
    ch = (yt.channels().list(part="id", mine=True).execute().get("items") or [{}])[0]
    if ch.get("id") != PRIMARY_CH:
        return

    bstate = json.load(open(BURST_LOG, encoding="utf-8-sig")) if os.path.exists(BURST_LOG) else {"uploaded": {}}
    dstate = json.load(open(DAILY_LOG, encoding="utf-8-sig")) if os.path.exists(DAILY_LOG) else {"uploaded": {}}

    for item in WAVE2_QUEUE:
        k = item["key"]
        if k in (bstate.get("uploaded") or {}) or k in (dstate.get("uploaded") or {}) or not os.path.exists(item["file"]):
            continue
        body = {
            "snippet": {"title": item["title"][:98], "description": item["desc"][:4900], "categoryId": "22", "tags": item["tags"]},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        try:
            req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(item["file"], mimetype="video/mp4", resumable=True))
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            vid = resp["id"]
            if item.get("thumb") and os.path.exists(item["thumb"]):
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(item["thumb"], mimetype="image/png")).execute()
                except Exception:
                    pass
            rec = {"youtube_id": vid, "youtube_url": f"https://youtu.be/{vid}", "published_utc": datetime.now(timezone.utc).isoformat()}
            bstate.setdefault("uploaded", {})[k] = rec
            if "Viral" in k:
                dstate.setdefault("uploaded", {})[k] = rec
            print(f"  [WAVE 2 LIVE] {k} -> {rec['youtube_url']}")
        except HttpError as ex:
            print(f"  [WAVE 2 STOP] {k}: {str(ex)[:130]}")
            break

    json.dump(bstate, open(BURST_LOG, "w", encoding="utf-8", newline="\n"), indent=2)
    json.dump(dstate, open(DAILY_LOG, "w", encoding="utf-8", newline="\n"), indent=2)


if __name__ == "__main__":
    main()
