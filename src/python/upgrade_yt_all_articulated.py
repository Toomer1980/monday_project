import json
import os
import re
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
THUMB_DIR = os.path.join(ROOT, "Content_Vault_52Weeks", "thumbnails")
STATE_FP = os.path.join(ROOT, "data", "yt_clean_4k_overhaul_state.json")
DAILY_LOG = os.path.join(ROOT, "data", "daily_viral_shorts_log.json")
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"

# Old double-text Shorts from before the clean 4K rebuild -> privatize immediately
OLD_DOUBLE_TEXT_IDS = {"se86L4yjRcw", "g1B1VQ0Syqw", "f40q0oEYzJ0", "StLaXBIH4Ko", "_LcxwFH2Za0", "i5HxX_qLFS4"}

VALUE_LADDER_BLOCK = (
    "------------------------------------------------------------\n"
    "ORACLE SYSTEMS LLC // OFFICIAL 4K STOREFRONT & COLLECTOR DROPS\n"
    "------------------------------------------------------------\n"
    f"- Fibonacci Collector Apparel (CDX-001 to CDX-006, $28-$47, US Printed):\n  {BASE_CAT}?cat=merch&src=yt_desc\n\n"
    f"- Aura 4D Volumetric & 432Hz Starter Pack ($49, Instant Download):\n  {BASE_CAT}?cat=core&src=yt_desc\n\n"
    f"- Studio Commercial 4K VFX Pack ($499, Full Agency Rights):\n  {BASE_CAT}?sku=animation_studio_4d_pack&src=yt_desc\n\n"
    f"- Bespoke 4K Cinema 4D Master Suite ($2,500, Custom Brand Colors + Stems):\n  {BASE_CAT}?sku=bespoke_4k_cinema_suite&src=yt_desc\n\n"
    "Mastered in native 4K UHD (BT.709 color space) with broadcast -14 LUFS 48kHz harmonic audio.\n"
    "Stay in the light and you will be alright.\n"
)

CLEAN_REUPLOADS = [
    (
        "Codex_Viral_CDX-001.mp4",
        "Only 144 Will Ever Exist // CDX-001 4D Volumetric Collector Tee #Shorts",
        "Before observation, every symbol holds infinite states.\n\n"
        f"Claim Fibonacci Drop CDX-001 ($28, strictly capped at 144 units):\n{BASE_CAT}?sku=CDX-001&src=yt_4k_short\n\n"
        + VALUE_LADDER_BLOCK +
        "#Shorts #4DArt #SacredGeometry #Fibonacci #Streetwear #432Hz #OracleSystems",
        ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "432Hz", "OracleSystems"],
    ),
    (
        "Codex_Viral_CDX-002.mp4",
        "Only 233 Will Ever Exist // CDX-002 4D Volumetric Collector Tee #Shorts",
        "Until a boundary folds flat ink across space.\n\n"
        f"Claim Fibonacci Drop CDX-002 ($29, strictly capped at 233 units):\n{BASE_CAT}?sku=CDX-002&src=yt_4k_short\n\n"
        + VALUE_LADDER_BLOCK +
        "#Shorts #4DArt #SacredGeometry #Fibonacci #Streetwear #432Hz #OracleSystems",
        ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "432Hz", "OracleSystems"],
    ),
    (
        "Codex_Viral_CDX-003.mp4",
        "Only 377 Will Ever Exist // CDX-003 Living Signal Collector Tee #Shorts",
        "Turning silent geometry into a living signal.\n\n"
        f"Claim Fibonacci Drop CDX-003 ($31, strictly capped at 377 units):\n{BASE_CAT}?sku=CDX-003&src=yt_4k_short\n\n"
        + VALUE_LADDER_BLOCK +
        "#Shorts #4DArt #SacredGeometry #Fibonacci #Streetwear #432Hz #OracleSystems",
        ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "432Hz", "OracleSystems"],
    ),
    (
        "Tarot_Viral_00.mp4",
        "STOP SCROLLING // 0 THE FOOL 432Hz 4D Volumetric Signal #Shorts",
        "A bold reset unlocks an unexpected opening this week. Put on headphones and hold this 432Hz alignment.\n\n"
        + VALUE_LADDER_BLOCK +
        "#Shorts #Tarot #432Hz #DailyTarot #4DArt #SacredGeometry #OracleSystems",
        ["Shorts", "Tarot", "432Hz", "DailyTarot", "4DArt", "SacredGeometry", "OracleSystems"],
    ),
]

LONGFORM_ARTICULATED = {
    "GB62pokYJSs": (
        "4K UHD Volumetric 4D Tesseract // Week 06 Sovereign Alignment (432Hz Cinema Master)",
        "Native 3840x2160 4K volumetric 4D hypercube visualization engineered with precision 432Hz harmonic audio for deep focus, studio display loops, and commercial motion backgrounds.\n\n"
        + VALUE_LADDER_BLOCK +
        "#4KUHD #4DArt #432Hz #SacredGeometry #MotionDesign #VFX #OracleSystems",
        os.path.join(THUMB_DIR, "Week_06_Sovereign_Alignment_THUMB.png"),
    ),
    "5jCVSlOwlfo": (
        "4K UHD Volumetric 4D Tesseract // Week 07 Sovereign Alignment (528Hz Cinema Master)",
        "Native 3840x2160 4K volumetric 4D geometric render synchronized with 528Hz harmonic resonance. Built for high-acuity 4K displays, studio visual reels, and immersive ambient sessions.\n\n"
        + VALUE_LADDER_BLOCK +
        "#4KUHD #4DArt #528Hz #SacredGeometry #MotionDesign #VFX #OracleSystems",
        os.path.join(THUMB_DIR, "Week_07_Sovereign_Alignment_THUMB.png"),
    ),
}


def get_yt():
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    return build("youtube", "v3", credentials=c)


def main():
    print("\n" + "=" * 80)
    print(" [3/5] UPGRADING LIVE YOUTUBE CHANNEL (THUMBNAILS, ARTICULATED COPY & CLEAN 4K SHORTS)")
    print("=" * 80)
    yt = get_yt()
    ch = (yt.channels().list(part="id,contentDetails", mine=True).execute().get("items") or [{}])[0]
    if ch.get("id") != PRIMARY_CH:
        print(f"  [ABORT] Channel mismatch: {ch.get('id')}")
        return

    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {"privatized": [], "reuploaded": {}, "articulated": []}
    dstate = json.load(open(DAILY_LOG, encoding="utf-8-sig")) if os.path.exists(DAILY_LOG) else {"uploaded": {}}

    # A. Privatize old double-text Shorts so zero flawed videos stay visible
    for vid in sorted(OLD_DOUBLE_TEXT_IDS):
        if vid in (state.get("privatized") or []):
            continue
        try:
            yt.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "private"}}).execute()
            state.setdefault("privatized", []).append(vid)
            print(f"  [PRIVATIZED DOUBLE-TEXT] https://youtu.be/{vid}")
        except HttpError as ex:
            print(f"  [SKIP PRIV] {vid}: {str(ex)[:95]}")
            if "quotaExceeded" in str(ex):
                break

    # B. Articulate titles, descriptions & apply new 1920x1080 thumbnails on all public videos
    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50).execute().get("items") or []
    vids = [it["contentDetails"]["videoId"] for it in pl_items if it.get("contentDetails", {}).get("videoId")]
    vlist = yt.videos().list(part="snippet,status,contentDetails", id=",".join(vids[:50])).execute().get("items") or [] if vids else []

    for v in vlist:
        if (v.get("status") or {}).get("privacyStatus") != "public":
            continue
        vid = v["id"]
        snip = v.get("snippet") or {}
        cur_title = snip.get("title") or ""
        cur_desc = snip.get("description") or ""
        cat_id = snip.get("categoryId") or "22"

        if vid in LONGFORM_ARTICULATED:
            new_title, new_desc, thumb_fp = LONGFORM_ARTICULATED[vid]
            try:
                yt.videos().update(
                    part="snippet",
                    body={"id": vid, "snippet": {"title": new_title[:98], "description": new_desc[:4900], "categoryId": cat_id, "tags": ["4KUHD", "4DArt", "SacredGeometry", "432Hz", "528Hz", "VFX", "OracleSystems"]}},
                ).execute()
                if os.path.exists(thumb_fp):
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb_fp, mimetype="image/png")).execute()
                print(f"  [ARTICULATED + THUMB] https://youtu.be/{vid} -> '{new_title[:58]}'")
            except HttpError as ex:
                print(f"  [WARN ARTICULATE] {vid}: {str(ex)[:110]}")
                if "quotaExceeded" in str(ex):
                    break
        else:
            # Check for any Week 08..14 long-form uploads (e.g. from Wave 2 burst) and attach redone 1920x1080 thumb + articulated description
            wk_m = re.search(r"Week[\s_]*0?(\d+)", cur_title, re.I)
            if wk_m and int(wk_m.group(1)) >= 6:
                ep = int(wk_m.group(1))
                tf = glob.glob(os.path.join(THUMB_DIR, f"Week_{ep:02d}_*_THUMB.png"))
                if tf:
                    try:
                        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(tf[0], mimetype="image/png")).execute()
                        print(f"  [THUMB APPLIED] Week {ep:02d} -> https://youtu.be/{vid}")
                    except HttpError:
                        pass
            if "ORACLE SYSTEMS LLC // OFFICIAL 4K STOREFRONT" not in cur_desc:
                new_desc = (cur_desc.strip() + "\n\n" + VALUE_LADDER_BLOCK)[:4900]
                try:
                    yt.videos().update(
                        part="snippet",
                        body={"id": vid, "snippet": {"title": cur_title[:98], "description": new_desc, "categoryId": cat_id, "tags": list(snip.get("tags") or [])[:12]}},
                    ).execute()
                    print(f"  [DESC ARTICULATED] https://youtu.be/{vid}")
                except HttpError as ex:
                    if "quotaExceeded" in str(ex):
                        break

    # C. Upload clean native 4K Vertical Shorts (CDX-001, CDX-002, CDX-003, Tarot_00)
    up_cnt = 0
    for fn, title, desc, tags in CLEAN_REUPLOADS:
        if fn in (state.get("reuploaded") or {}):
            print(f"  [4K ALREADY LIVE] {fn} -> {state['reuploaded'][fn]['youtube_url']}")
            continue
        fp = os.path.join(VIRAL_DIR, fn)
        if not os.path.exists(fp):
            continue
        try:
            req = yt.videos().insert(
                part="snippet,status",
                body={
                    "snippet": {"title": title[:98], "description": desc[:4900], "categoryId": "22", "tags": tags},
                    "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
                },
                media_body=MediaFileUpload(fp, mimetype="video/mp4", resumable=True),
            )
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            vid = resp["id"]
            rec = {"youtube_id": vid, "youtube_url": f"https://youtu.be/{vid}", "published_utc": datetime.now(timezone.utc).isoformat()}
            state.setdefault("reuploaded", {})[fn] = rec
            dstate.setdefault("uploaded", {})[fn] = rec
            up_cnt += 1
            print(f"  [4K CLEAN UPLOADED] {fn:<24} -> {rec['youtube_url']}")
        except HttpError as ex:
            print(f"  [YT STOP QUOTA] {fn}: {str(ex)[:125]}")
            break

    json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    json.dump(dstate, open(DAILY_LOG, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"  [YT OVERHAUL DONE] PrivatizedOld={len(state.get('privatized') or [])} | Clean4KUploaded={up_cnt}")


if __name__ == "__main__":
    main()
