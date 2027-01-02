import argparse
import json
import os
import re
import sys
import webbrowser
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.render_4k_nvenc_master import render_hd_thumbnail  # noqa: E402

PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
STATE_FP = os.path.join(ROOT, "data", "yt_audited_state.json")
THUMB_DIR = os.path.join(ROOT, "Content_Vault_52Weeks", "thumbnails", "audited")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=yt_channel"
JUNK_PAT = re.compile(r"\b(test|debug|tmp|temp|draft|untitled|sample|check|demo)\b", re.I)


def parse_seconds(iso_dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_dur or "")
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def get_yt():
    td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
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
        json.dump(td, open(TOKEN_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    return build("youtube", "v3", credentials=creds)


def fetch_all_videos(yt):
    ch_items = yt.channels().list(part="snippet,contentDetails,statistics", mine=True).execute().get("items") or []
    if not ch_items:
        raise RuntimeError("No YouTube channel found on this OAuth token.")
    ch = ch_items[0]
    cid = ch.get("id", "")
    ctitle = (ch.get("snippet") or {}).get("title", "Unknown")
    print(f"[CHANNEL] {ctitle} (ID={cid})")
    if cid != PRIMARY_CH:
        print(f"[ABORT] Token points to {cid}, expected {PRIMARY_CH}. Re-run: python modules\\reauth_youtube.py")
        sys.exit(1)

    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    vids = []
    page_token = None
    while len(vids) < 100:
        resp = yt.playlistItems().list(
            part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=page_token
        ).execute()
        for it in resp.get("items") or []:
            vid = (it.get("contentDetails") or {}).get("videoId")
            if vid:
                vids.append(vid)
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    details = []
    for i in range(0, len(vids), 50):
        chunk = vids[i:i + 50]
        vr = yt.videos().list(part="snippet,contentDetails,status,statistics", id=",".join(chunk)).execute()
        details.extend(vr.get("items") or [])
    return details


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true", help="Privatize SD/junk/sub-15s public videos and force-upgrade remaining thumbnails/descriptions")
    ap.add_argument("--wipe-legacy", action="store_true", help="Set ALL existing non-4K-Master public videos to private (clean slate, reversible)")
    ap.add_argument("--publish-4k", type=int, default=0, help="Upload pre-rendered 4K UHD master for week N (e.g. --publish-4k 6)")
    args = ap.parse_args()

    # 1. Expose any hidden errors from previous auditor runs
    if os.path.exists(STATE_FP):
        prev = json.load(open(STATE_FP, encoding="utf-8-sig"))
        errs = [(k, v.get("desc_err"), v.get("thumb_err")) for k, v in prev.items() if v.get("desc_err") or v.get("thumb_err")]
        if errs:
            print("=== HIDDEN ERRORS FROM PREVIOUS AUDITOR RUN ===")
            for vid, de, te in errs[:8]:
                print(f"  {vid} | desc_err={de} | thumb_err={te}")
        else:
            done_thumbs = sum(1 for v in prev.values() if v.get("thumb_upgraded"))
            print(f"[PRIOR STATE] {len(prev)} videos tracked | {done_thumbs} marked thumb_upgraded (skipped on repeat runs)")

    yt = get_yt()
    videos = fetch_all_videos(yt)

    print("\n" + "=" * 96)
    print(f"{'VIDEO ID':13s} | {'PRIVACY':8s} | {'DEF':3s} | {'SEC':5s} | {'VIEWS':6s} | TITLE")
    print("-" * 96)
    for v in videos:
        vid = v["id"]
        sn = v.get("snippet") or {}
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        stats = v.get("statistics") or {}
        sec = parse_seconds(cd.get("duration", ""))
        print(
            f"{vid:13s} | {st.get('privacyStatus','?'):8s} | {cd.get('definition','?'):3s} | "
            f"{sec:5d} | {str(stats.get('viewCount','0')):6s} | {(sn.get('title') or '')[:48]}"
        )
    print("=" * 96)

    if args.wipe_legacy:
        hidden = 0
        for v in videos:
            vid = v["id"]
            title = (v.get("snippet") or {}).get("title") or ""
            priv = (v.get("status") or {}).get("privacyStatus", "")
            if priv != "public" or "4K UHD" in title.upper():
                continue
            try:
                yt.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "private"}}).execute()
                hidden += 1
                print(f"  [HIDDEN -> PRIVATE] {vid} | {title[:55]}")
            except Exception as ex:
                print(f"  [ERR PRIVATIZING {vid}] {ex}")
        print(f"\n[CLEAN SLATE COMPLETE] Set {hidden} legacy public video(s) to PRIVATE (reversible in YouTube Studio).")

    elif args.fix:
        os.makedirs(THUMB_DIR, exist_ok=True)
        quarantined, fixed_desc, fixed_thumb = 0, 0, 0
        verify_needed = False

        for idx, v in enumerate(videos):
            vid = v["id"]
            sn = v.get("snippet") or {}
            st = v.get("status") or {}
            cd = v.get("contentDetails") or {}
            title = sn.get("title") or "Oracle Systems 4D Transmission"
            desc = sn.get("description") or ""
            priv = st.get("privacyStatus", "")
            defn = (cd.get("definition") or "").lower()
            sec = parse_seconds(cd.get("duration", ""))

            if priv != "public":
                continue

            is_junk = (defn != "hd") or (sec < 15) or bool(JUNK_PAT.search(title))
            if is_junk:
                try:
                    yt.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "private"}}).execute()
                    quarantined += 1
                    print(f"  [QUARANTINED -> PRIVATE] {vid} (def={defn}, sec={sec}s) | {title[:45]}")
                except Exception as ex:
                    print(f"  [ERR QUARANTINE {vid}] {ex}")
                continue

            # Force-upgrade description if missing tracked catalog URL
            if "src=yt_channel" not in desc:
                clean_desc = (
                    f"{title}\n\n"
                    "Oracle Systems LLC // 4K UHD 4D/5D Harmonic Media & Collector Drops\n"
                    f"Live Storefront: {CATALOG_URL}\n"
                    "B2B 4K VFX Inquiries: Toomer1980@gmail.com\n"
                    "Stay in the light and you'll be alright."
                )
                try:
                    yt.videos().update(
                        part="snippet",
                        body={
                            "id": vid,
                            "snippet": {
                                "title": title,
                                "description": clean_desc,
                                "categoryId": sn.get("categoryId", "22"),
                                "tags": ["OracleSystems", "4K", "4D", "432Hz", "SovereignCore"],
                            },
                        },
                    ).execute()
                    fixed_desc += 1
                except Exception as ex:
                    print(f"  [DESC ERR {vid}] {ex}")

            # Force-upload crisp 2x-LANCZOS HD thumbnail on non-Short public videos
            if "#shorts" not in title.lower() and sec > 60:
                th_fp = os.path.join(THUMB_DIR, f"OVERHAUL_THUMB_{vid}.png")
                render_hd_thumbnail(title, "ORACLE SYSTEMS LLC // 4K UHD HARMONIC ARCHIVE", th_fp, palette_idx=idx)
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(th_fp, mimetype="image/png")).execute()
                    fixed_thumb += 1
                    print(f"  [THUMB UPGRADED] {vid} | {title[:45]}")
                except Exception as ex:
                    msg = str(ex)
                    print(f"  [THUMB ERR {vid}] {msg[:180]}")
                    if "403" in msg or "forbidden" in msg.lower() or "permissions" in msg.lower():
                        verify_needed = True

        print(f"\n[OVERHAUL SUMMARY] QuarantinedToPrivate={quarantined} | DescriptionsUpgraded={fixed_desc} | ThumbsUpgraded={fixed_thumb}")
        if verify_needed:
            print("[ACTION REQUIRED] YouTube blocked custom thumbnails (403). Opening https://www.youtube.com/verify now.")
            print("Verify your channel phone number once, then re-run: python modules\\youtube_channel_overhaul.py --fix")
            webbrowser.open("https://www.youtube.com/verify")

    if args.publish_4k > 0:
        wk = args.publish_4k
        stem = f"Week_{wk:02d}_Sovereign_Alignment"
        mp4 = os.path.join(VAULT_DIR, f"{stem}.mp4")
        th = os.path.join(VAULT_DIR, "thumbnails", f"{stem}_THUMB.png")
        if not os.path.exists(mp4):
            print(f"[ABORT] Missing 4K master: {mp4}")
            return
        title = f"4K UHD 4D Sovereign Alignment (432Hz Binaural Resonance) // Episode {wk:02d}"
        desc = (
            f"Native 3840x2160 4K UHD 4D polytope harmonic visual + 432Hz stereo binaural alignment.\n\n"
            f"Oracle Systems LLC Live Storefront & Collector Drops:\n{CATALOG_URL}\n"
            "B2B 4K VFX & Custom Pipeline Inquiries: Toomer1980@gmail.com\n"
            "Stay in the light and you'll be alright."
        )
        print(f"\n[UPLOADING 4K MASTER] {os.path.basename(mp4)} ({round(os.path.getsize(mp4)/(1024*1024), 1)} MB)...")
        media = MediaFileUpload(mp4, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
        req = yt.videos().insert(
            part="snippet,status",
            body={
                "snippet": {"title": title, "description": desc, "categoryId": "22",
                            "tags": ["4K", "432Hz", "Binaural", "4D", "SacredGeometry", "OracleSystems"]},
                "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
            },
            media_body=media,
        )
        import socket, time
        socket.setdefaulttimeout(180)
        resp, retries = None, 0
        while resp is None:
            try:
                status, resp = req.next_chunk(num_retries=5)
                retries = 0
                if status:
                    print(f"  Upload progress: {int(status.progress() * 100)}%")
            except Exception as ex:
                retries += 1
                if retries > 10:
                    raise
                print(f"  [YT RETRY {retries}/10] {type(ex).__name__}, waiting {min(60, 5*retries)}s...")
                time.sleep(min(60, 5 * retries))
        new_id = resp["id"]
        print(f"[LIVE 4K PUBLISHED] https://youtu.be/{new_id}")
        if os.path.exists(th):
            try:
                yt.thumbnails().set(videoId=new_id, media_body=MediaFileUpload(th, mimetype="image/png")).execute()
                print(f"[4K THUMB SET] Attached {os.path.basename(th)}")
            except Exception as ex:
                print(f"[4K THUMB ERR] {ex}")


if __name__ == "__main__":
    main()
