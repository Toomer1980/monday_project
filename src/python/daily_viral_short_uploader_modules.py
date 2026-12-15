import glob
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
TAROT_DIR = os.path.join(ROOT, "deliverables", "tarot_shorts")
PREV_DIR = os.path.join(ROOT, "static", "previews")
TMP_DIR = os.path.join(ROOT, "logs", "overlay_tmp")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
STATE_FP = os.path.join(ROOT, "data", "daily_viral_shorts_log.json")
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"


def clean_stale_temps():
    removed = 0
    for pattern in ("*.tmp.mp4", "*.faststart.mp4"):
        for fp in glob.glob(os.path.join(VIRAL_DIR, pattern)) + glob.glob(os.path.join(TAROT_DIR, pattern)):
            try:
                os.remove(fp)
                removed += 1
            except Exception:
                pass
    return removed


def get_yt():
    td = json.load(open(YT_TOK, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        with open(YT_TOK, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return build("youtube", "v3", credentials=creds)


def get_x_token():
    try:
        from modules.x_oauth2_client import get_valid_access_token
        return get_valid_access_token()
    except Exception:
        tok_fp = os.path.join(ROOT, "config", "x_oauth2_token.json")
        if os.path.exists(tok_fp):
            return (json.load(open(tok_fp, encoding="utf-8-sig")).get("access_token") or "").strip()
    return ""


def build_short_queue():
    os.makedirs(VIRAL_DIR, exist_ok=True)
    # Collect all available upgraded shorts from viral_shorts and tarot_shorts
    files = sorted(glob.glob(os.path.join(VIRAL_DIR, "*.mp4")))
    if len(files) < 15:
        for t_fp in sorted(glob.glob(os.path.join(TAROT_DIR, "Tarot_PreRendered_*.mp4"))):
            dst = os.path.join(VIRAL_DIR, os.path.basename(t_fp).replace("PreRendered_", "Viral_"))
            if not os.path.exists(dst):
                try:
                    import shutil
                    shutil.copy2(t_fp, dst)
                except Exception:
                    pass
        files = sorted(glob.glob(os.path.join(VIRAL_DIR, "*.mp4")))

    queue = []
    for i, fp in enumerate(files[:15]):
        bn = os.path.basename(fp)
        sku_m = None
        for code in ("CDX-001", "CDX-002", "CDX-003", "CDX-004", "CDX-005", "CDX-006"):
            if code in bn:
                sku_m = code
                break
        if sku_m:
            cta_url = f"{BASE_CAT}?sku={sku_m}&src=yt_daily_short"
            title = f"4D Volumetric Collector Drop {sku_m} // Limited Fibonacci Edition #Shorts"
            x_txt = f"Daily 4D Drop: {sku_m} is LIVE. Claim here -> {cta_url} #Shorts #4DArt #OracleSystems"
        else:
            cta_url = f"{BASE_CAT}?cat=merch&src=yt_daily_short"
            title = f"432Hz 4D Oracle Transmission #{i+1:02d} // Stay in the Light #Shorts"
            x_txt = f"432Hz 4D Oracle Transmission #{i+1:02d}. Stay in the light -> {cta_url} #Tarot #432Hz #Shorts"

        desc = (
            f"{title}\n\n"
            f"Shop Collector Drops & 4K Vault:\n{cta_url}\n\n"
            "Full 4K 432Hz Master: https://youtu.be/GB62pokYJSs\n"
            "Stay in the light and you'll be alright.\n"
            "#Shorts #4DArt #SacredGeometry #432Hz #OracleSystems"
        )
        queue.append({"file": fp, "name": bn, "title": title, "desc": desc, "x_txt": x_txt})
    return queue


def main():
    once = "--once" in sys.argv
    cleaned = clean_stale_temps()
    queue = build_short_queue()
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {"uploaded": {}}
    uploaded = state.get("uploaded") or {}

    print("=" * 74)
    print(f" DAILY VIRAL SHORTS PIPELINE (Queue={len(queue)}/15 | Uploaded={len(uploaded)}/{len(queue)} | CleanedTemps={cleaned})")
    print("=" * 74)

    next_item = next((item for item in queue if item["name"] not in uploaded), None)
    if not next_item:
        print("  [ALL DONE] All 15 viral Shorts in queue have been published.")
        return

    if not once:
        print(f"  [NEXT IN ROTATION] {next_item['name']} -> {next_item['title']}")
        return

    yt = get_yt()
    ch = (yt.channels().list(part="id", mine=True).execute().get("items") or [{}])[0]
    if ch.get("id") != PRIMARY_CH:
        print(f"  [ABORT] Channel mismatch: {ch.get('id')}")
        return

    body = {
        "snippet": {
            "title": next_item["title"][:98],
            "description": next_item["desc"][:4900],
            "categoryId": "22",
            "tags": ["Shorts", "4DArt", "SacredGeometry", "432Hz", "OracleSystems"],
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(next_item["file"], mimetype="video/mp4", resumable=True),
    )
    resp = None
    while resp is None:
        _, resp = req.next_chunk()

    vid = resp["id"]
    yt_url = f"https://youtu.be/{vid}"
    x_url = ""
    xtok = get_x_token()
    if xtok:
        try:
            xr = requests.post(
                "https://api.x.com/2/tweets",
                headers={"Authorization": f"Bearer {xtok}", "Content-Type": "application/json"},
                json={"text": f"{next_item['x_txt']} {yt_url}"[:280]},
                timeout=20,
            )
            if xr.status_code in (200, 201):
                tid = (xr.json().get("data") or {}).get("id", "")
                if tid:
                    x_url = f"https://x.com/i/web/status/{tid}"
        except Exception:
            pass

    uploaded[next_item["name"]] = {
        "youtube_id": vid,
        "youtube_url": yt_url,
        "x_url": x_url,
        "published_utc": datetime.now(timezone.utc).isoformat(),
    }
    state["uploaded"] = uploaded
    state["updated_utc"] = datetime.now(timezone.utc).isoformat()
    with open(STATE_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, indent=2)

    print(f"  [PUBLISHED] {next_item['name']} -> {yt_url} | X={x_url or 'N/A'}")
    print("=" * 74)


if __name__ == "__main__":
    main()
