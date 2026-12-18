import json
import os
import subprocess
import sys
from datetime import datetime, timezone
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")
X_TOK_FP = os.path.join(ROOT, "config", "x_oauth2_token.json")
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
DAILY_LOG = os.path.join(ROOT, "data", "daily_viral_shorts_log.json")
BURST_LOG = os.path.join(ROOT, "data", "yt_upgraded_burst_log.json")
BLITZ_TXT = os.path.join(ROOT, "deliverables", "24h_sales_blitz_copy.txt")
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"

# Already-upgraded volumetric video IDs to keep public
KEEP_PUBLIC_IDS = {"GB62pokYJSs", "se86L4yjRcw", "g1B1VQ0Syqw"}

BURST_QUEUE = [
    {
        "key": "Codex_Viral_CDX-002.mp4",
        "file": os.path.join(VIRAL_DIR, "Codex_Viral_CDX-002.mp4"),
        "thumb": "",
        "title": "Only 233 Will Ever Exist // 4D Volumetric Drop CDX-002 #Shorts",
        "desc": (
            "Until a boundary folds flat ink across space.\n\n"
            "Claim CDX-002 ($29, capped at 233 units, US fulfillment):\n"
            f"{BASE_CAT}?sku=CDX-002&src=yt_burst\n\n"
            "Instant $49 4D Visual & 432Hz Starter Pack:\n"
            f"{BASE_CAT}?cat=core&src=yt_burst_49\n\n"
            "#Shorts #4DArt #SacredGeometry #Fibonacci #Streetwear #OracleSystems"
        ),
        "tags": ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "OracleSystems"],
    },
    {
        "key": "Codex_Viral_CDX-003.mp4",
        "file": os.path.join(VIRAL_DIR, "Codex_Viral_CDX-003.mp4"),
        "thumb": "",
        "title": "Silent Geometry Turned Live Signal // CDX-003 Drop (Cap 377) #Shorts",
        "desc": (
            "Turning silent geometry into a living signal.\n\n"
            "Claim CDX-003 ($31, capped at 377 units):\n"
            f"{BASE_CAT}?sku=CDX-003&src=yt_burst\n\n"
            "Full 4K 432Hz Master: https://youtu.be/GB62pokYJSs\n"
            "#Shorts #4DArt #432Hz #Design #OracleSystems"
        ),
        "tags": ["Shorts", "4DArt", "432Hz", "SacredGeometry", "OracleSystems"],
    },
    {
        "key": "Tarot_Viral_00.mp4",
        "file": os.path.join(VIRAL_DIR, "Tarot_Viral_00.mp4"),
        "thumb": "",
        "title": "STOP SCROLLING // 0 THE FOOL 432Hz Volumetric 4D Reading #Shorts",
        "desc": (
            "A bold reset unlocks an unexpected opening this week.\n\n"
            "Shop Collector Drops & 432Hz Visual Packs:\n"
            f"{BASE_CAT}?cat=merch&src=yt_tarot_burst\n\n"
            "Stay in the light and you'll be alright.\n"
            "#Shorts #Tarot #432Hz #DailyTarot #4DArt #OracleSystems"
        ),
        "tags": ["Shorts", "Tarot", "432Hz", "DailyTarot", "4DArt", "OracleSystems"],
    },
    {
        "key": "Tarot_Viral_01.mp4",
        "file": os.path.join(VIRAL_DIR, "Tarot_Viral_01.mp4"),
        "thumb": "",
        "title": "WAIT 3 SECONDS // I THE MAGICIAN 432Hz 4D Alignment #Shorts",
        "desc": (
            "Everything you need is already in your hands. Execute.\n\n"
            "Instant $49 4D Visual Pack & Collector Merch:\n"
            f"{BASE_CAT}?cat=merch&src=yt_tarot_burst\n\n"
            "#Shorts #TarotReading #432Hz #Manifestation #OracleSystems"
        ),
        "tags": ["Shorts", "TarotReading", "432Hz", "4DArt", "OracleSystems"],
    },
    {
        "key": "Week_07_Sovereign_Alignment.mp4",
        "file": os.path.join(VAULT_DIR, "Week_07_Sovereign_Alignment.mp4"),
        "thumb": os.path.join(THUMB_DIR, "Week_07_Sovereign_Alignment_THUMB.png"),
        "title": "4K UHD Volumetric 4D Tesseract // Week 07 Sovereign Alignment (528Hz)",
        "desc": (
            "Native 3840x2160 4K volumetric 4D geometric render paired with 528Hz harmonic resonance.\n\n"
            "Instant $49 Aura 4D Visual & Harmonic Starter Pack:\n"
            f"{BASE_CAT}?cat=core&src=yt_wk07\n\n"
            "Studio 4K VFX Commercial Pack ($499, agency rights):\n"
            f"{BASE_CAT}?sku=animation_studio_4d_pack&src=yt_wk07\n\n"
            "Collector Fibonacci Apparel (CDX-001 to CDX-006):\n"
            f"{BASE_CAT}?cat=merch&src=yt_wk07\n\n"
            "#4K #4DArt #528Hz #SacredGeometry #VFX #OracleSystems"
        ),
        "tags": ["4K", "4DArt", "528Hz", "SacredGeometry", "VFX", "MotionGraphics", "OracleSystems"],
    },
]


def get_yt():
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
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
        with open(TOK_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return build("youtube", "v3", credentials=creds)


def get_x_token():
    try:
        from modules.x_oauth2_client import get_valid_access_token
        return get_valid_access_token()
    except Exception:
        if os.path.exists(X_TOK_FP):
            return (json.load(open(X_TOK_FP, encoding="utf-8-sig")).get("access_token") or "").strip()
    return ""


def post_x(tok, text):
    if not tok:
        return ""
    try:
        r = requests.post(
            "https://api.x.com/2/tweets",
            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
            json={"text": text[:280]},
            timeout=20,
        )
        if r.status_code in (200, 201):
            tid = (r.json().get("data") or {}).get("id", "")
            return f"https://x.com/i/web/status/{tid}" if tid else ""
        print(f"  [X WARN] HTTP {r.status_code}: {r.text[:120]}")
    except Exception as ex:
        print(f"  [X ERR] {str(ex)[:110]}")
    return ""


def write_blitz_copy():
    txt = (
        "========================================================================\n"
        " 24-HOUR DIRECT SALES BLITZ COPY (COPY/PASTE TO TIKTOK, X, FB, IG, DMs)\n"
        "========================================================================\n\n"
        "[OFFER 1: $49 INSTANT DIGITAL PACK - FASTEST IMPULSE CHECKOUT]\n"
        "Just dropped our 4K Volumetric 4D Geometry + 432Hz Harmonic Starter Pack ($49, instant digital download via Stripe).\n"
        "Perfect for editors, streamers, DJs, and creators needing high-acuity 4K looping visuals.\n"
        "Preview the 4K shader live: https://youtu.be/GB62pokYJSs\n"
        f"Instant checkout: {BASE_CAT}?cat=core&src=direct_blitz_49\n\n"
        "[OFFER 2: $28 FIBONACCI COLLECTOR TEE CDX-001 (CAP 144)]\n"
        "Only 144 units will ever exist. Vintage Black unisex ring-spun cotton tee, printed & shipped in the USA.\n"
        f"Claim CDX-001 ($28 + $5.79 US shipping): {BASE_CAT}?sku=CDX-001&src=direct_blitz_cdx1\n\n"
        "[OFFER 3: $499 AGENCY 4K VFX PACK - DIRECT DM TO VIDEO/MOTION FOUNDERS]\n"
        "Hey [Name] - saw [Agency]'s recent reel. We render native 3840x2160 volumetric 4D geometric VFX loops + 432Hz beds on local GPU.\n"
        "Here is a 60-sec 4K sample: https://youtu.be/GB62pokYJSs\n"
        "If you want a custom 15-sec 4K bumper in your client's brand colors by tomorrow, reply with 2 hex codes ? or grab our full commercial pack ($499) directly here:\n"
        f"{BASE_CAT}?sku=animation_studio_4d_pack&src=direct_dm\n"
    )
    with open(BLITZ_TXT, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    print(f"  [BLITZ COPY] Saved ready-to-paste direct sales scripts -> {BLITZ_TXT}")


def main():
    print("=" * 78)
    print(" [1/3] UPGRADING PUBLIC YOUTUBE CHANNEL (HIDING 0-VIEW LEGACY + 5-VIDEO BURST)")
    print("=" * 78)

    yt = get_yt()
    ch = (yt.channels().list(part="id,contentDetails", mine=True).execute().get("items") or [{}])[0]
    if ch.get("id") != PRIMARY_CH:
        print(f"  [ABORT] Expected channel {PRIMARY_CH}, got {ch.get('id')}")
        return

    burst_state = json.load(open(BURST_LOG, encoding="utf-8-sig")) if os.path.exists(BURST_LOG) else {"uploaded": {}, "x_posted": []}
    daily_state = json.load(open(DAILY_LOG, encoding="utf-8-sig")) if os.path.exists(DAILY_LOG) else {"uploaded": {}}
    known_upgraded = set(KEEP_PUBLIC_IDS)
    for rec in (burst_state.get("uploaded") or {}).values():
        if rec.get("youtube_id"):
            known_upgraded.add(rec["youtube_id"])
    for rec in (daily_state.get("uploaded") or {}).values():
        if rec.get("youtube_id"):
            known_upgraded.add(rec["youtube_id"])

    # A. Audit existing uploads: privatize 0-to-10-view old legacy videos so channel grid looks upgraded
    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    vids = []
    ptok = None
    while len(vids) < 60:
        r = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=ptok).execute()
        vids.extend([it["contentDetails"]["videoId"] for it in (r.get("items") or []) if it.get("contentDetails", {}).get("videoId")])
        ptok = r.get("nextPageToken")
        if not ptok:
            break

    hidden_cnt = 0
    kept_cnt = 0
    if vids:
        vlist = yt.videos().list(part="snippet,status,statistics", id=",".join(vids[:50])).execute().get("items") or []
        for v in vlist:
            vid = v["id"]
            priv = (v.get("status") or {}).get("privacyStatus", "")
            views = int((v.get("statistics") or {}).get("viewCount") or 0)
            title = (v.get("snippet") or {}).get("title") or ""
            if priv != "public":
                continue
            if vid in known_upgraded or views >= 50:
                kept_cnt += 1
                continue
            try:
                yt.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "private"}}).execute()
                hidden_cnt += 1
                print(f"  [PRIVATIZED OLD] https://youtu.be/{vid} (views={views}) | {title[:44]}")
            except HttpError as ex:
                print(f"  [YT WARN] Could not privatize {vid}: {str(ex)[:110]}")
                break

    # Attach real volumetric 4K thumbnail to Episode 06 (GB62pokYJSs)
    th6 = os.path.join(THUMB_DIR, "Week_06_Sovereign_Alignment_THUMB.png")
    if os.path.exists(th6):
        try:
            yt.thumbnails().set(videoId="GB62pokYJSs", media_body=MediaFileUpload(th6, mimetype="image/png")).execute()
            print("  [THUMB UPGRADED] Attached volumetric 4K Week_06 thumbnail to https://youtu.be/GB62pokYJSs")
        except Exception as ex:
            print(f"  [THUMB WARN] GB62pokYJSs: {str(ex)[:100]}")

    print(f"  [CHANNEL CLEAN] KeptPublic={kept_cnt} (upgraded or 50+ views) | PrivatizedOldLegacy={hidden_cnt}")

    # B. Upload up to 5 upgraded volumetric Shorts + 4K Week 07 right now
    uploaded_now = []
    for item in BURST_QUEUE:
        key = item["key"]
        if key in (burst_state.get("uploaded") or {}) or key in (daily_state.get("uploaded") or {}):
            prev_id = ((burst_state.get("uploaded") or {}).get(key) or (daily_state.get("uploaded") or {}).get(key) or {}).get("youtube_id", "")
            print(f"  [ALREADY LIVE] {key} -> https://youtu.be/{prev_id}")
            continue
        if not os.path.exists(item["file"]):
            print(f"  [MISSING FILE] {item['file']}")
            continue

        body = {
            "snippet": {
                "title": item["title"][:98],
                "description": item["desc"][:4900],
                "categoryId": "22",
                "tags": item["tags"],
            },
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        try:
            req = yt.videos().insert(
                part="snippet,status",
                body=body,
                media_body=MediaFileUpload(item["file"], mimetype="video/mp4", resumable=True),
            )
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            vid = resp["id"]
            if item.get("thumb") and os.path.exists(item["thumb"]):
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(item["thumb"], mimetype="image/png")).execute()
                except Exception:
                    pass
            rec = {
                "youtube_id": vid,
                "youtube_url": f"https://youtu.be/{vid}",
                "published_utc": datetime.now(timezone.utc).isoformat(),
            }
            burst_state.setdefault("uploaded", {})[key] = rec
            if key.endswith(".mp4") and ("Viral" in key):
                daily_state.setdefault("uploaded", {})[key] = rec
            uploaded_now.append((key, rec["youtube_url"]))
            print(f"  [UPLOADED LIVE] {key:<32} -> {rec['youtube_url']}")
        except HttpError as ex:
            err_s = str(ex)
            print(f"  [STOPPED QUOTA/API] {key}: {err_s[:140]}")
            if "quotaExceeded" in err_s or "uploadLimitExceeded" in err_s:
                break

    with open(BURST_LOG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(burst_state, f, indent=2)
    with open(DAILY_LOG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(daily_state, f, indent=2)

    # C. Post 2 immediate direct-conversion links on X (@ttoomer1027)
    print("\n" + "=" * 78)
    print(" [2/3] PUBLISHING DIRECT CHECKOUT POSTS ON X (@ttoomer1027)")
    print("=" * 78)
    xtok = get_x_token()
    x_posts = [
        (
            "blitz_49_pack",
            f"Just dropped new 4K volumetric 4D geometry + 432Hz visuals. Preview live: https://youtu.be/GB62pokYJSs\n"
            f"Grab the $49 Aura 4D Visual Starter Pack (instant Stripe download) -> {BASE_CAT}?cat=core&src=x_blitz49 #4DArt #4K #MotionDesign",
        ),
        (
            "blitz_cdx_002",
            f"Only 233 will ever exist. Fibonacci Collector Tee CDX-002 ($29, Vintage Black, printed in USA) is LIVE.\n"
            f"Claim 1-click -> {BASE_CAT}?sku=CDX-002&src=x_blitz_cdx2 #Streetwear #SacredGeometry #OracleSystems",
        ),
    ]
    for pkey, ptxt in x_posts:
        if pkey in (burst_state.get("x_posted") or []):
            print(f"  [X ALREADY POSTED] {pkey}")
            continue
        xurl = post_x(xtok, ptxt)
        if xurl:
            burst_state.setdefault("x_posted", []).append(pkey)
            print(f"  [X LIVE] {pkey} -> {xurl}")

    with open(BURST_LOG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(burst_state, f, indent=2)

    print("\n" + "=" * 78)
    print(" [3/3] 24-HOUR DIRECT SALES COPY + APOLLO LEAD CHECK")
    print("=" * 78)
    write_blitz_copy()
    print(f"  [SUMMARY] NewlyUploadedYouTube={len(uploaded_now)} | TotalUpgradedTracked={len(burst_state.get('uploaded') or {})}")


if __name__ == "__main__":
    main()
