import glob
import json
import os
import re
import sys
import time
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
OVERHAUL_LOG = os.path.join(ROOT, "data", "yt_clean_4k_overhaul_state.json")
BURST_LOG = os.path.join(ROOT, "data", "yt_upgraded_burst_log.json")
ROLLOUT_LOG = os.path.join(ROOT, "data", "yt_master_4k_rollout_state.json")
DAILY_LOG = os.path.join(ROOT, "data", "daily_viral_shorts_log.json")
CAPTIONS_FP = os.path.join(ROOT, "deliverables", "TIKTOK_REELS_VIRAL_CAPTIONS.txt")

PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"
BINGE_PL_TITLE = "Oracle Systems // 4K 4D Volumetric Visuals & Codex Drops"

VALUE_LADDER = (
    "============================================================\n"
    "SUPPORT THE SIGNAL: LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!\n"
    "============================================================\n"
    "ORACLE SYSTEMS LLC // OFFICIAL 4K STOREFRONT & COLLECTOR DROPS\n"
    "------------------------------------------------------------\n"
    f"- Fibonacci Collector Apparel (CDX-001 to CDX-006 ? Use code APEX10 for 10% OFF at https://d71auv-1c.myshopify.com):\n  {BASE_CAT}?cat=merch&src=yt_4k_master\n\n"
    f"- Aura 4D Volumetric & 432Hz Starter Pack ($49, Instant Download):\n  {BASE_CAT}?cat=core&src=yt_4k_master\n\n"
    f"- Studio Commercial 4K VFX Pack ($499, Full Agency Rights):\n  {BASE_CAT}?sku=animation_studio_4d_pack&src=yt_4k_master\n\n"
    f"- Bespoke 4K Cinema 4D Master Suite ($2,500, Custom Brand Colors + Stems):\n  {BASE_CAT}?sku=bespoke_4k_cinema_suite&src=yt_4k_master\n\n"
    f"- Sovereign Enterprise Autonomous Visual Pipeline ($5,000, White-Glove):\n  {BASE_CAT}?sku=sovereign_enterprise_retainer&src=yt_4k_master\n\n"
    "Mastered in native 4K (BT.709 color space) with broadcast -14 LUFS 48kHz stereo audio.\n"
    "Stay in the light and you will be alright.\n"
)

CODEX_META = [
    ("Codex_Viral_CDX-001.mp4", "CDX-001", "$28", "144", "Only 144 Will Ever Exist // CDX-001 4D Volumetric Collector Tee #Shorts", "Before observation, every symbol holds infinite states."),
    ("Codex_Viral_CDX-002.mp4", "CDX-002", "$29", "233", "Only 233 Will Ever Exist // CDX-002 4D Volumetric Collector Tee #Shorts", "Until a boundary folds flat ink across space."),
    ("Codex_Viral_CDX-003.mp4", "CDX-003", "$31", "377", "Only 377 Will Ever Exist // CDX-003 Living Signal Collector Tee #Shorts", "Turning silent geometry into a living signal."),
    ("Codex_Viral_CDX-004.mp4", "CDX-004", "$34", "610", "Only 610 Will Ever Exist // CDX-004 Time Signal Collector Tee #Shorts", "Travels through time at the speed of recognition."),
    ("Codex_Viral_CDX-005.mp4", "CDX-005", "$39", "987", "Only 987 Will Ever Exist // CDX-005 Mobius Edge Collector Tee #Shorts", "Inverting surface and meaning on one continuous edge."),
    ("Codex_Viral_CDX-006.mp4", "CDX-006", "$47", "1597", "FINAL FIBONACCI APEX // CDX-006 4D Volumetric Collector Tee #Shorts", "Where the observer creates the code and resets the loop."),
]

TAROT_META = [
    ("Tarot_Viral_00.mp4", "STOP SCROLLING // 0 THE FOOL 432Hz 4D Volumetric Signal #Shorts", "A bold reset unlocks an unexpected opening this week."),
    ("Tarot_Viral_01.mp4", "WAIT 3 SECONDS // I THE MAGICIAN 432Hz 4D Volumetric Pull #Shorts", "Everything you need is already in your hands. Execute."),
    ("Tarot_Viral_02.mp4", "SILENT SHIFT // II HIGH PRIESTESS 432Hz 4D Alignment #Shorts", "Trust the pattern you noticed twice today."),
    ("Tarot_Viral_03.mp4", "ABUNDANCE CODE // III THE EMPRESS 432Hz 4D Geometry #Shorts", "Creative momentum compounds faster than you expect."),
    ("Tarot_Viral_04.mp4", "LOCK IN NOW // IV THE EMPEROR 432Hz Sovereign Structure #Shorts", "Disciplined structure turns chaos into predictable income."),
    ("Tarot_Viral_05.mp4", "DECODE THIS // V THE HIEROPHANT 432Hz 4D Mastery Signal #Shorts", "Master the core fundamentals before scaling the system."),
    ("Tarot_Viral_06.mp4", "ALIGNMENT CHECK // VI THE LOVERS 432Hz 4D Decision Pull #Shorts", "One aligned decision replaces ten forced attempts."),
    ("Tarot_Viral_07.mp4", "MOMENTUM SURGE // VII THE CHARIOT 432Hz Green Light #Shorts", "Cut the distractions and press straight forward."),
    ("Tarot_Viral_08.mp4", "QUIET POWER // VIII STRENGTH 432Hz 4D Volumetric Focus #Shorts", "Calm persistence wins every high-stakes game."),
]

VAULT_META = [
    (6,  "432Hz", "GB62pokYJSs", "4K UHD Volumetric 4D Tesseract // Week 06 Sovereign Alignment (432Hz Cinema Master)"),
    (7,  "528Hz", "5jCVSlOwlfo", "4K UHD Volumetric 4D Tesseract // Week 07 Sovereign Alignment (528Hz Cinema Master)"),
    (8,  "639Hz", "",            "4K UHD Volumetric 4D Hypercube // Week 08 Sovereign Alignment (639Hz Cinema Master)"),
    (9,  "741Hz", "",            "4K UHD Volumetric 4D Geometry // Week 09 Sovereign Alignment (741Hz Cinema Master)"),
    (10, "852Hz", "",            "4K UHD Volumetric 4D Resonance // Week 10 Sovereign Alignment (852Hz Cinema Master)"),
    (11, "963Hz", "",            "4K UHD Volumetric 4D Harmonic // Week 11 Sovereign Alignment (963Hz Cinema Master)"),
    (12, "432Hz", "",            "4K UHD Volumetric 4D Coherence // Week 12 Sovereign Alignment (432Hz Cinema Master)"),
    (13, "528Hz", "",            "4K UHD Volumetric 4D Symmetry // Week 13 Sovereign Alignment (528Hz Cinema Master)"),
    (14, "639Hz", "",            "4K UHD Volumetric 4D Apex Master // Week 14 Sovereign Alignment (639Hz Cinema Master)"),
]


def load_json(fp, default):
    if os.path.exists(fp):
        try:
            return json.load(open(fp, encoding="utf-8-sig"))
        except Exception:
            pass
    return default


def save_json(fp, obj):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)


def get_yt():
    td = load_json(TOK_FP, {})
    c = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        save_json(TOK_FP, td)
    return build("youtube", "v3", credentials=c)


def get_x_token():
    try:
        from modules.x_oauth2_client import get_valid_access_token
        return get_valid_access_token()
    except Exception:
        return (load_json(X_TOK_FP, {}).get("access_token") or "").strip()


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
    except Exception:
        pass
    return ""


def ensure_binge_playlist(yt):
    try:
        r = yt.playlists().list(part="snippet", mine=True, maxResults=25).execute()
        for it in (r.get("items") or []):
            if (it.get("snippet") or {}).get("title") == BINGE_PL_TITLE:
                return it["id"]
        created = yt.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {"title": BINGE_PL_TITLE, "description": f"Native 4K volumetric 4D visuals and limited Fibonacci Codex drops. Storefront: {BASE_CAT}"},
                "status": {"privacyStatus": "public"},
            },
        ).execute()
        return created.get("id", "")
    except Exception:
        return ""


def build_master_queue():
    q = []
    # 1. All 6 clean 4K Vertical Codex Shorts first (highest purchase intent)
    for fn, sku, price, cap, title, line in CODEX_META:
        fp = os.path.join(VIRAL_DIR, fn)
        if os.path.exists(fp):
            desc = (
                f"{line}\n\n"
                f"Claim Fibonacci Collector Drop {sku} ({price}, strictly capped at {cap} units, US fulfilled):\n"
                f"{BASE_CAT}?sku={sku}&src=yt_4k_short\n\n"
                + VALUE_LADDER
                + "#Shorts #4DArt #SacredGeometry #Fibonacci #Streetwear #432Hz #OracleSystems"
            )
            x_txt = f"Native 4K Drop {sku} ({price}, Cap {cap}) is LIVE. Claim -> {BASE_CAT}?sku={sku}&src=x_4k #4DArt #Streetwear"
            q.append({"key": fn, "kind": "short", "file": fp, "thumb": "", "title": title, "desc": desc, "tags": ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "432Hz", "OracleSystems"], "x_txt": x_txt})

    # 2. All 9 clean 4K UHD Long-Form Masters (Week 06-14)
    for ep, freq, known_id, title in VAULT_META:
        mp4s = [p for p in glob.glob(os.path.join(VAULT_DIR, f"Week_{ep:02d}_*.mp4")) if ".tmp." not in p and ".master." not in p]
        if not mp4s:
            continue
        fp = sorted(mp4s)[0]
        fn = os.path.basename(fp)
        th = os.path.join(THUMB_DIR, fn.replace(".mp4", "_THUMB.png"))
        desc = (
            f"Native 3840x2160 4K UHD volumetric 4D hypercube visualization synchronized with precision {freq} harmonic audio. "
            "Engineered for high-acuity 4K displays, studio visual reels, commercial motion backgrounds, and deep alignment.\n\n"
            + VALUE_LADDER
            + f"#4KUHD #4DArt #{freq} #SacredGeometry #VFX #MotionDesign #OracleSystems"
        )
        x_txt = f"Native 4K UHD 4D Volumetric Master (Week {ep:02d} // {freq}) just dropped. Studio VFX Pack ($499) & $49 Starter -> {BASE_CAT}?cat=core&src=x_4k #4K #VFX"
        q.append({"key": fn, "kind": "longform", "known_id": known_id, "file": fp, "thumb": th if os.path.exists(th) else "", "title": title, "desc": desc, "tags": ["4KUHD", "4DArt", freq, "SacredGeometry", "VFX", "MotionDesign", "OracleSystems"], "x_txt": x_txt})

    # 3. All 9 clean 4K Vertical Tarot Shorts
    for fn, title, line in TAROT_META:
        fp = os.path.join(VIRAL_DIR, fn)
        if os.path.exists(fp):
            desc = (
                f"{line} Put on headphones and hold this 432Hz volumetric 4D alignment.\n\n"
                + VALUE_LADDER
                + "#Shorts #Tarot #432Hz #DailyTarot #4DArt #SacredGeometry #OracleSystems"
            )
            x_txt = f"432Hz 4D Volumetric Transmission LIVE. Shop Collector Drops & $49 4K Visual Pack -> {BASE_CAT}?cat=merch&src=x_tarot #Tarot #432Hz"
            q.append({"key": fn, "kind": "short", "file": fp, "thumb": "", "title": title, "desc": desc, "tags": ["Shorts", "Tarot", "432Hz", "DailyTarot", "4DArt", "SacredGeometry", "OracleSystems"], "x_txt": x_txt})
    return q


def export_tiktok_reels_captions():
    lines = [
        "========================================================================",
        " INSTANT TIKTOK SHOP & INSTAGRAM REELS UPLOAD PACK (ALL 15 4K SHORTS)",
        " Folder: C:\\Users\\toome\\OneDrive\\Desktop\\SovereignCore\\deliverables\\viral_shorts",
        "========================================================================",
        "",
    ]
    for fn, sku, price, cap, _, line in CODEX_META:
        lines.append(f"[{fn}] (Tag TikTok Shop product {sku})")
        lines.append(f"Only {cap} will ever exist. Fibonacci Drop {sku} ({price}) - {line} Rendered in native 4K 4D geometry + 432Hz resonance. Tap the shop link to claim before the {cap} cap closes. #TikTokShop #StreetwearDrop #4DArt #SacredGeometry #Fibonacci #OracleSystems")
        lines.append("")
    for fn, _, line in TAROT_META:
        lines.append(f"[{fn}]")
        lines.append(f"Stop scrolling if this 432Hz volumetric signal found you. {line} Headphones on and stay in the light. Collector drops & 4K packs in bio. #TarotTok #432Hz #DailyTarot #4DArt #SacredGeometry #OracleSystems")
        lines.append("")
    with open(CAPTIONS_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def main():
    max_uploads = 5
    for i, a in enumerate(sys.argv):
        if a == "--max-uploads" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            max_uploads = int(sys.argv[i + 1])

    export_tiktok_reels_captions()
    queue = build_master_queue()

    overhaul = load_json(OVERHAUL_LOG, {"reuploaded": {}, "privatized": []})
    burst = load_json(BURST_LOG, {"uploaded": {}})
    rollout = load_json(ROLLOUT_LOG, {"live_clean_4k": {}, "privatized_stale": []})
    daily = load_json(DAILY_LOG, {"uploaded": {}})

    live_map = rollout.setdefault("live_clean_4k", {})
    # Seed already-verified clean 4K uploads from overhaul log & known Week 06/07 masters
    for k, rec in (overhaul.get("reuploaded") or {}).items():
        if rec.get("youtube_id"):
            live_map.setdefault(k, rec)
    for item in queue:
        if item.get("known_id") and item["key"] not in live_map:
            live_map[item["key"]] = {"youtube_id": item["known_id"], "youtube_url": f"https://youtu.be/{item['known_id']}", "verified": True}
        # Keep Week 08..14 if already uploaded in burst log (native 4K longform had no ghost text)
        if item["kind"] == "longform" and item["key"] in (burst.get("uploaded") or {}) and item["key"] not in live_map:
            live_map[item["key"]] = burst["uploaded"][item["key"]]

    yt = get_yt()
    ch = (yt.channels().list(part="id", mine=True).execute().get("items") or [{}])[0]
    if ch.get("id") != PRIMARY_CH:
        print(f"  [ABORT] Channel mismatch: {ch.get('id')}")
        return

    # Step A: Privatize any pre-overhaul Wave 2 Shorts from burst_log that are NOT in clean overhaul reuploads
    clean_ids = {rec.get("youtube_id") for rec in live_map.values() if rec.get("youtube_id")}
    for bk, brec in (burst.get("uploaded") or {}).items():
        bvid = (brec or {}).get("youtube_id", "")
        if not bvid or bvid in clean_ids or bvid in (rollout.get("privatized_stale") or []) or bvid in (overhaul.get("privatized") or []):
            continue
        if "Viral" in bk:
            try:
                yt.videos().update(part="status", body={"id": bvid, "status": {"privacyStatus": "private"}}).execute()
                rollout.setdefault("privatized_stale", []).append(bvid)
                print(f"  [PRIVATIZED STALE SHORT] {bk} -> https://youtu.be/{bvid}")
            except HttpError as ex:
                if "quotaExceeded" in str(ex):
                    break

    binge_pl = ensure_binge_playlist(yt)
    xtok = get_x_token()

    pending = [it for it in queue if it["key"] not in live_map]
    print("=" * 80)
    print(f" MASTER 4K YOUTUBE ROLLOUT | TotalLibrary={len(queue)} | AlreadyLive4K={len(live_map)} | Pending={len(pending)} | WaveMax={max_uploads}")
    print("=" * 80)

    uploaded_this_wave = 0
    x_posted = 0
    quota_hit = False

    for item in pending:
        if uploaded_this_wave >= max_uploads:
            break
        fp = item["file"]
        sz_mb = os.path.getsize(fp) / 1048576.0
        if sz_mb < 4.5:
            print(f"  [SKIP LOW-RES] {item['key']} is only {sz_mb:.1f} MB; skipping until 4K mastered.")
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
                media_body=MediaFileUpload(fp, mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024),
            )
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            vid = resp["id"]
            yt_url = f"https://youtu.be/{vid}"

            # Attach redone 1920x1080 cinema thumbnail for long-form 4K masters
            if item.get("thumb") and os.path.exists(item["thumb"]):
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(item["thumb"], mimetype="image/png")).execute()
                except Exception:
                    pass

            # Chain straight into public Binge Loop Playlist
            if binge_pl:
                try:
                    yt.playlistItems().insert(
                        part="snippet",
                        body={"snippet": {"playlistId": binge_pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                    ).execute()
                except Exception:
                    pass

            # Cross-post up to 2 direct-checkout tweets per wave to X (@ttoomer1027)
            x_url = ""
            if xtok and x_posted < 2:
                x_url = post_x(xtok, f"{item['x_txt']} {yt_url}")
                if x_url:
                    x_posted += 1

            rec = {
                "youtube_id": vid,
                "youtube_url": yt_url,
                "x_url": x_url,
                "size_mb": round(sz_mb, 1),
                "published_utc": datetime.now(timezone.utc).isoformat(),
            }
            live_map[item["key"]] = rec
            if item["kind"] == "short":
                daily.setdefault("uploaded", {})[item["key"]] = rec
            uploaded_this_wave += 1
            save_json(ROLLOUT_LOG, rollout)
            save_json(DAILY_LOG, daily)
            print(f"  [LIVE 4K #{uploaded_this_wave}] {item['key']:<34} ({sz_mb:>5.1f} MB) -> {yt_url}" + (f" | X={x_url}" if x_url else ""))
        except HttpError as ex:
            err_txt = str(ex)
            print(f"  [QUOTA/API PAUSE] {item['key']}: {err_txt[:140]}")
            if "quotaExceeded" in err_txt or "uploadLimitExceeded" in err_txt:
                quota_hit = True
            break

    save_json(ROLLOUT_LOG, rollout)
    save_json(DAILY_LOG, daily)

    rem = len([it for it in queue if it["key"] not in live_map])
    print("-" * 80)
    print(f" [ROLLOUT SUMMARY] UploadedNow={uploaded_this_wave} | TotalLiveClean4K={len(live_map)}/{len(queue)} | Remaining={rem} | QuotaPaused={quota_hit}")
    if rem > 0:
        print(" [AUTO-CONTINUE]   SovereignCore_YT_Master4K_Rollout_315AM will automatically upload the next 5 at 3:15 AM EST daily until 24/24 are live.")
    print(f" [TIKTOK/REELS]    Captions exported -> {CAPTIONS_FP}")
    print("=" * 80)


if __name__ == "__main__":
    main()
