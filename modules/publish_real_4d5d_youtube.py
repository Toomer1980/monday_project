_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import argparse
import glob
import io
import json
import os
import re
import subprocess
import time
import requests
from PIL import Image

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
TOK_P = os.path.join(PDIR, "config", "youtube_token.json")
PUB_P = os.path.join(PDIR, "config", "public_url.txt")
FULL_DIR = os.path.join(PDIR, "Content_Vault_4D_Full")
SHORTS_DIR = os.path.join(PDIR, "Content_Vault_4D_Shorts")
THUMB_DIR = os.path.join(PDIR, "Content_Vault_4D_Thumbnails")
CH_MD = os.path.join(PDIR, "reports", "YouTube_Chapter_Timestamps.md")
STATE_P = os.path.join(PDIR, "data", "youtube_ultra_4d5d_uploads.json")
REP_OUT = os.path.join(PDIR, "reports", "YouTube_Live_Publish_Report.md")


def load_state():
    if os.path.exists(STATE_P):
        try:
            return json.load(open(STATE_P, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"uploaded_files": {}, "unlisted_old_ids": []}


def save_state(st):
    os.makedirs(os.path.dirname(STATE_P), exist_ok=True)
    json.dump(st, open(STATE_P, "w", encoding="utf-8"), indent=2)


def get_pub_url():
    if os.path.exists(PUB_P):
        u = open(PUB_P, "r", encoding="utf-8").read().strip().rstrip("/")
        if u.startswith("http"):
            return u
    return "https://oraclesystemsllc.com"


def get_fresh_access_token():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = Credentials.from_authorized_user_file(TOK_P)
    if not creds.valid or creds.expired or not creds.token:
        creds.refresh(Request())
        try:
            open(TOK_P, "w", encoding="utf-8").write(creds.to_json())
        except Exception:
            pass
    return creds.token


def load_chapters_for(slug_hint):
    if os.path.exists(CH_MD):
        txt = open(CH_MD, "r", encoding="utf-8").read()
        blocks = re.split(r"(?m)^##\s+", txt)
        for blk in blocks[1:]:
            lines = blk.strip().splitlines()
            if lines and slug_hint.lower() in lines[0].lower():
                ts = [ln.strip() for ln in lines[1:] if re.match(r"^\d{2}:\d{2}\s+", ln.strip())]
                if ts:
                    return "\n".join(ts[:7])
    return (
        "00:00 Opening 4D Tesseract Portal & Collective Shift\n"
        "01:40 Card 1 - Past Catalyst\n"
        "03:07 Card 2 - Present Mobius Turning Point\n"
        "04:22 Card 3 - 5D Guiding Signal\n"
        "05:52 Card 4 - Radiant Breakthrough\n"
        "07:19 Card 5 - Sovereign Mastery\n"
        "08:42 Complete 5-Card 4D/5D Integration"
    )


def build_thumb_bytes(match_keywords):
    thumbs = sorted(glob.glob(os.path.join(THUMB_DIR, "*.jpg")))
    if not thumbs:
        return None, ""
    chosen = thumbs[0]
    for tp in thumbs:
        bn = os.path.basename(tp).lower()
        if all(k.lower() in bn for k in match_keywords):
            chosen = tp
            break
    else:
        for tp in thumbs:
            bn = os.path.basename(tp).lower()
            if any(k.lower() in bn for k in match_keywords):
                chosen = tp
                break
    with Image.open(chosen) as im:
        im = im.convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=90, optimize=True)
        return buf.getvalue(), os.path.basename(chosen)


def set_custom_thumbnail_http(token, video_id, match_keywords):
    data, tname = build_thumb_bytes(match_keywords)
    if not data:
        return False, "No thumbnail file found"
    url = f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}&uploadType=media"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"}
    r = requests.post(url, headers=headers, data=data, timeout=(20, 90))
    if r.status_code in (200, 201):
        return True, f"Uploaded {tname} ({len(data)//1024} KB)"
    if r.status_code == 403:
        return False, "NEEDS_PHONE_VERIFY (verify once at https://www.youtube.com/verify to unlock custom API thumbnails)"
    return False, f"HTTP {r.status_code}: {r.text[:140]}"


def prepare_dsl_upload_file(src_mp4, max_mb=140.0):
    mb = os.path.getsize(src_mp4) / (1024.0 ** 2)
    if mb <= max_mb:
        return src_mp4
    opt_mp4 = src_mp4.replace(".mp4", "_YT_OPT.mp4")
    if os.path.exists(opt_mp4) and os.path.getsize(opt_mp4) > 5 * 1024 * 1024:
        print(f"  [DSL-OPT CACHED] Using {os.path.basename(opt_mp4)} ({os.path.getsize(opt_mp4)/(1024**2):.1f} MB)")
        return opt_mp4
    print(f"  [DSL-OPT] Compressing {os.path.basename(src_mp4)} ({mb:.1f} MB) -> crisp 1080p/30fps YouTube bitrate...")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
        "-i", src_mp4,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-maxrate", "2200k", "-bufsize", "4400k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", opt_mp4,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    if res.returncode == 0 and os.path.exists(opt_mp4) and os.path.getsize(opt_mp4) > 5 * 1024 * 1024:
        print(f"  [DSL-OPT PASS] Ready -> {os.path.basename(opt_mp4)} ({os.path.getsize(opt_mp4)/(1024**2):.1f} MB)")
        return opt_mp4
    return src_mp4


def upload_video_requests_resumable(token, file_path, title, description, tags):
    """Pure requests/urllib3 Google Resumable Upload (1MB chunks, true HTTP 308 handling, zero httplib2 bug)."""
    total_size = os.path.getsize(file_path)
    meta = {
        "snippet": {
            "title": title[:98],
            "description": description[:4900],
            "tags": tags,
            "categoryId": "24",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    init_url = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
    init_headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(total_size),
        "X-Upload-Content-Type": "video/mp4",
    }
    init_r = requests.post(init_url, headers=init_headers, data=json.dumps(meta).encode("utf-8"), timeout=(20, 60))
    if init_r.status_code not in (200, 201) or "Location" not in init_r.headers:
        raise RuntimeError(f"Resumable init failed (HTTP {init_r.status_code}): {init_r.text[:220]}")
    session_uri = init_r.headers["Location"]

    chunk_size = 1024 * 1024  # 1 MB (exact multiple of 256 KB)
    offset = 0
    last_printed_pct = -10
    retries = 0
    max_retries = 12
    sess = requests.Session()

    with open(file_path, "rb") as f:
        while offset < total_size:
            f.seek(offset)
            chunk = f.read(chunk_size)
            if not chunk:
                break
            end_byte = offset + len(chunk) - 1
            headers = {
                "Content-Length": str(len(chunk)),
                "Content-Type": "video/mp4",
                "Content-Range": f"bytes {offset}-{end_byte}/{total_size}",
            }
            try:
                r = sess.put(session_uri, headers=headers, data=chunk, allow_redirects=False, timeout=(25, 180))
                if r.status_code in (200, 201):
                    data = r.json()
                    print(f"    -> Uploading {os.path.basename(file_path)}: 100%", flush=True)
                    return data["id"]
                if r.status_code == 308:
                    retries = 0
                    rng = r.headers.get("Range", "")
                    m = re.search(r"bytes=0-(\d+)", rng)
                    offset = int(m.group(1)) + 1 if m else (end_byte + 1)
                    pct = int((offset / float(total_size)) * 100)
                    if pct >= last_printed_pct + 10:
                        print(f"    -> Uploading {os.path.basename(file_path)}: {pct}% ({offset//(1024*1024)}/{total_size//(1024*1024)} MB)", flush=True)
                        last_printed_pct = pct
                    continue
                if r.status_code in (500, 502, 503, 504) and retries < max_retries:
                    retries += 1
                    wait = min(25, 3 * retries)
                    print(f"    [RETRY {retries}/{max_retries}] HTTP {r.status_code}, probing offset in {wait}s...", flush=True)
                    time.sleep(wait)
                    probe = sess.put(session_uri, headers={"Content-Range": f"bytes */{total_size}"}, allow_redirects=False, timeout=(20, 45))
                    if probe.status_code == 308:
                        m = re.search(r"bytes=0-(\d+)", probe.headers.get("Range", ""))
                        offset = int(m.group(1)) + 1 if m else 0
                    continue
                raise RuntimeError(f"Chunk upload failed HTTP {r.status_code}: {r.text[:220]}")
            except requests.RequestException as ex:
                if retries < max_retries:
                    retries += 1
                    wait = min(25, 3 * retries)
                    print(f"    [NET RETRY {retries}/{max_retries}] {str(ex)[:90]} -> probing offset in {wait}s...", flush=True)
                    time.sleep(wait)
                    try:
                        probe = sess.put(session_uri, headers={"Content-Range": f"bytes */{total_size}"}, allow_redirects=False, timeout=(20, 45))
                        if probe.status_code in (200, 201):
                            return probe.json()["id"]
                        if probe.status_code == 308:
                            m = re.search(r"bytes=0-(\d+)", probe.headers.get("Range", ""))
                            offset = int(m.group(1)) + 1 if m else 0
                    except Exception:
                        pass
                else:
                    raise
    raise RuntimeError("Upload loop ended without YouTube video ID")


def relink_live_shorts_http(token, st, flagship_url, pub):
    short_keys = ["Short_01_Sudden_Breakthrough_4D_MAX.mp4", "Short_13_Abundance_Magnet_4D_MAX.mp4"]
    hdrs = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    updated = 0
    for sk in short_keys:
        vid = (st.get("uploaded_files") or {}).get(sk)
        if not vid:
            continue
        try:
            g = requests.get(f"https://www.googleapis.com/youtube/v3/videos?part=snippet&id={vid}", headers=hdrs, timeout=20)
            items = g.json().get("items") or []
            if not items:
                continue
            snip = items[0]["snippet"]
            snip["description"] = (
                f"WATCH THE FULL 10-MINUTE 1080p 4D TESSERACT & 5D MOBIUS READING:\n{flagship_url}\n\n"
                f"-- LIVE INTERACTIVE 4D TESSERACT & 5D MOBIUS TAROT PORTAL:\n{pub}/store\n\n"
                f"-- ORDER YOUR CUSTOM PERSONALIZED 5D AURA READING ($49):\n{pub}/go/auravideo49?utm_source=yt_ultra_short&utm_medium=desc&utm_campaign={sk}\n\n"
                f"-- $15 4D/5D CREATOR ASSET PACK (Tesseract + Mobius Loops & 2K Templates):\n{pub}/go/assetpack15?utm_source=yt_ultra_short&utm_medium=desc&utm_campaign={sk}\n\n"
                f"-- $15/MO SOVEREIGN 5D MEMBER VAULT:\n{pub}/go/vaultsub15?utm_source=yt_ultra_short&utm_medium=desc&utm_campaign={sk}\n\n"
                "Comment I CLAIM THIS 5D SHIFT below.\n"
                "#Shorts #TarotReading #4DTesseract #5DMobius #OracleSystems"
            )
            p = requests.put("https://www.googleapis.com/youtube/v3/videos?part=snippet", headers=hdrs, data=json.dumps({"id": vid, "snippet": snip}).encode("utf-8"), timeout=25)
            if p.status_code == 200:
                updated += 1
                print(f"  [SHORT RE-LINKED] https://youtu.be/{vid} -> now points straight to {flagship_url}")
        except Exception as ex:
            print(f"  [SHORT RE-LINK NOTE] {vid}: {str(ex)[:110]}")
    return updated


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thumbs-only", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(TOK_P):
        print("[ERROR] config\\youtube_token.json not found!")
        return

    token = get_fresh_access_token()
    st = load_state()
    pub = get_pub_url()

    full_queue = [
        {
            "key": "Week_02_Silent_Abundance_Financial_Breakthrough_REAL_FULL.mp4",
            "path": os.path.join(FULL_DIR, "Week_02_Silent_Abundance_Financial_Breakthrough_REAL_FULL.mp4"),
            "title": "Silent Abundance & Financial Breakthrough | Full 4D/5D Living Tarot Reading (Timeless)",
            "thumb_keys": ["week_02", "silent_abundance"],
            "chapter_hint": "Week_02",
            "tags": ["tarot reading", "silent abundance", "financial breakthrough", "4D tesseract", "5D mobius", "Oracle Systems", "timeless tarot"],
        },
        {
            "key": "Week_01_Sudden_Breakthrough_4D_MAX.mp4",
            "path": os.path.join(FULL_DIR, "Week_01_Sudden_Breakthrough_4D_MAX.mp4"),
            "title": "Sudden Breakthrough & Financial Shift | Full 10-Min 4D Tesseract & 5D Mobius Tarot Reading",
            "thumb_keys": ["week_01", "sudden_breakthrough"],
            "chapter_hint": "Week_01",
            "tags": ["tarot reading", "timeless tarot", "4D tesseract", "5D mobius", "financial breakthrough", "Oracle Systems", "collective tarot"],
        },
    ]

    if args.thumbs_only:
        for item in full_queue:
            vid = (st.get("uploaded_files") or {}).get(item["key"])
            if vid:
                ok, note = set_custom_thumbnail_http(token, vid, item["thumb_keys"])
                print(f"  [{'PASS' if ok else 'NOTE'}] https://youtu.be/{vid} -> {note}")
        return

    lines = ["# Oracle Systems LLC - Full-Length 16:9 4D/5D YouTube Publish Report", ""]
    flagship_url = ""
    needs_verify = False
    uploaded_now = 0

    for item in full_queue:
        if not os.path.exists(item["path"]):
            print(f"[SKIP] Missing: {item['path']}")
            continue
        if item["key"] in st.get("uploaded_files", {}):
            vid = st["uploaded_files"][item["key"]]
            url = f"https://youtu.be/{vid}"
            print(f"[ALREADY LIVE] {item['key']} -> {url}")
            if "Week_01" in item["key"] or not flagship_url:
                flagship_url = url
            continue

        upload_path = prepare_dsl_upload_file(item["path"], max_mb=140.0)
        chaps = load_chapters_for(item["chapter_hint"])
        desc = (
            f"{item['title']}\n"
            "Full-length 1080p/30fps living 4D Tesseract and 5D Mobius ray-traced tarot reading with warm Irish studio narration.\n\n"
            "CHAPTERS:\n"
            f"{chaps}\n\n"
            f"-- STEP INTO THE LIVE 4D TESSERACT & 5D MOBIUS TAROT PORTAL:\n{pub}/store\n\n"
            f"-- ORDER YOUR CUSTOM PERSONALIZED 5D AURA READING ($49):\n{pub}/go/auravideo49?utm_source=yt_ultra_full&utm_medium=desc&utm_campaign={item['key']}\n\n"
            f"-- $15 4D/5D CREATOR ASSET PACK (Loops + 2K QHD Templates):\n{pub}/go/assetpack15?utm_source=yt_ultra_full&utm_medium=desc&utm_campaign={item['key']}\n\n"
            f"-- $15/MO SOVEREIGN 5D MEMBER VAULT:\n{pub}/go/vaultsub15?utm_source=yt_ultra_full&utm_medium=desc&utm_campaign={item['key']}\n\n"
            f"-- $1,500 TURNKEY 4D/5D CREATOR STACK & $49,999 PRO_NODE:\n{pub}/go/fullstorefront?utm_source=yt_ultra_full&utm_medium=desc&utm_campaign={item['key']}\n\n"
            "Comment I CLAIM THIS 5D ALIGNMENT below.\n"
            "#TarotReading #TimelessTarot #4DTesseract #5DMobius #OracleSystems #Abundance"
        )

        print(f"\n>>> [PURE-HTTP RESUMABLE UPLOAD] {os.path.basename(upload_path)} ({os.path.getsize(upload_path)/(1024**2):.1f} MB)...")
        try:
            token = get_fresh_access_token()
            vid = upload_video_requests_resumable(token, upload_path, item["title"], desc, item["tags"])
            st.setdefault("uploaded_files", {})[item["key"]] = vid
            save_state(st)
            url = f"https://youtu.be/{vid}"
            uploaded_now += 1
            if "Week_01" in item["key"] or not flagship_url:
                flagship_url = url
            print(f"  [LIVE ON YOUTUBE VIDEOS TAB] {url}")

            time.sleep(2)
            ok_t, thumb_note = set_custom_thumbnail_http(token, vid, item["thumb_keys"])
            if "NEEDS_PHONE_VERIFY" in thumb_note:
                needs_verify = True
            print(f"  [THUMBNAIL {'PASS' if ok_t else 'ACTION NEEDED'}] {thumb_note}")
            lines.append(f"- **LIVE 16:9 FULL `{item['key']}`** -> {url} | Thumbnail: {thumb_note}")
        except Exception as ex:
            print(f"  [UPLOAD ERROR] {item['key']}: {str(ex)[:220]}")
            lines.append(f"- **FAILED `{item['key']}`**: {str(ex)[:220]}")

    if flagship_url:
        print(f"\n>>> [CROSS-LINKING LIVE SHORTS] Pointing Short_01 & Short_13 -> {flagship_url} ...")
        relinked = relink_live_shorts_http(get_fresh_access_token(), st, flagship_url, pub)
        lines.append(f"- **Live Shorts Cross-Linked to Flagship Full Episode:** {relinked} -> {flagship_url}")

    open(REP_OUT, "w", encoding="utf-8", newline="").write("\n".join(lines) + "\n")
    print(f"\n[FULL-EPISODE PUBLISH COMPLETE] Newly Live Full Episodes: {uploaded_now} | Flagship: {flagship_url or 'pending'}")
    if needs_verify:
        print("[THUMBNAIL ACTION] Verify once at https://www.youtube.com/verify then run:")
        print("  python .\\Modules\\publish_real_4d5d_youtube.py --thumbs-only")


if __name__ == "__main__":
    main()
