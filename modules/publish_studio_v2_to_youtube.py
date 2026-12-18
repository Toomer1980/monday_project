import json
import os
import sys
import time
from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
STUDIO_DIR = os.path.join(ROOT, "deliverables", "studio_4k_v1")
STATE_FP = os.path.join(ROOT, "data", "studio_v2_yt_published.json")

CHUNK_SIZE = 2 * 1024 * 1024  # 2 MB (multiple of 256 KB; ideal for Frontier DSL)

# PERMANENTLY LOCKED TO WARM IRISH FEMALE VOICE (en-IE-EmilyNeural)
UPLOADS = [
    {
        "key": "flagship_ie_4k",
        "file": os.path.join(STUDIO_DIR, "Oracle_4K_4D_Iridescent_Flagship_IE.mp4"),
        "thumb": os.path.join(STUDIO_DIR, "Oracle_4K_4D_Shader_THUMB_1920x1080.jpg"),
        "title": "4D Liquid Obsidian in Native 4K (432Hz)",
        "desc": (
            "Real-time 4D stereographic liquid-obsidian & molten gold geometry rendered in native 4K "
            "with warm Irish voice-reactive 432Hz harmonic mastering.\n\n"
            "Interactive 4D Marketplace & 4K VFX Packs ($49-$499):\n"
            "https://sovereigncore-gateway.onrender.com/catalog?utm_source=youtube_long&utm_campaign=studio_v2_ie\n\n"
            "Limited Fibonacci Codex Streetwear (10% OFF with code APEX10):\n"
            "https://d71auv-1c.myshopify.com/?utm_source=youtube_long&utm_campaign=apex10\n\n"
            "Comment which two color frequencies you want folded next! #4K #4DGeometry #432Hz #GLSL #VisualArt"
        ),
        "tags": ["4K", "4D geometry", "432Hz", "GLSL shader", "generative art", "Oracle Systems", "VFX loops"],
    },
    {
        "key": "short_ie_4k",
        "file": os.path.join(STUDIO_DIR, "Oracle_4K_4D_Vertical_Short_IE.mp4"),
        "thumb": "",
        "title": "4D Gold Core Live on a 4GB GPU #Shorts",
        "desc": (
            "Watch real 4D geometry breathe with my voice in native 4K ? raymarched live on a 4GB RTX 2050.\n\n"
            "Drop your two favorite colors below!\n"
            "10% OFF Collector Drops (Code: APEX10): https://d71auv-1c.myshopify.com/?utm_source=youtube_shorts&utm_campaign=apex10\n"
            "Live 4D Interactive Stage: https://sovereigncore-gateway.onrender.com/catalog\n"
            "#Shorts #4DArt #4K #TechArt #Shader"
        ),
        "tags": ["Shorts", "4D art", "4K", "RTX 2050", "GLSL", "Oracle Systems"],
    },
]


def load_state():
    if os.path.exists(STATE_FP):
        try:
            return json.load(open(STATE_FP, encoding="utf-8-sig"))
        except Exception:
            pass
    return {"published": {}}


def save_state(st):
    os.makedirs(os.path.dirname(STATE_FP), exist_ok=True)
    with open(STATE_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, indent=2)


def get_session():
    td = json.load(open(YT_TOK, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    c.refresh(Request())
    td["token"] = c.token
    with open(YT_TOK, "w", encoding="utf-8", newline="\n") as f:
        json.dump(td, f, indent=2)
    return AuthorizedSession(c)


def query_resume_offset(sess, upload_url, total_size):
    r = sess.put(
        upload_url,
        headers={"Content-Length": "0", "Content-Range": f"bytes */{total_size}"},
        timeout=(20, 60),
    )
    if r.status_code in (200, 201):
        return total_size, r.json()
    if r.status_code == 308:
        rng = r.headers.get("Range", "")
        if "-" in rng:
            return int(rng.split("-")[-1]) + 1, None
        return 0, None
    raise RuntimeError(f"Resume probe HTTP {r.status_code}: {r.text[:140]}")


def upload_video_requests(sess, fp, meta):
    total_size = os.path.getsize(fp)
    init_url = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
    r0 = sess.post(
        init_url,
        headers={
            "X-Upload-Content-Length": str(total_size),
            "X-Upload-Content-Type": "video/mp4",
            "Content-Type": "application/json; charset=UTF-8",
        },
        json=meta,
        timeout=(20, 60),
    )
    if r0.status_code not in (200, 201) or "Location" not in r0.headers:
        raise RuntimeError(f"Init failed HTTP {r0.status_code}: {r0.text[:200]}")

    upload_url = r0.headers["Location"]
    offset = 0
    retries = 0
    last_pct = -1

    with open(fp, "rb") as f:
        while offset < total_size:
            f.seek(offset)
            chunk = f.read(CHUNK_SIZE)
            end = offset + len(chunk)
            hdrs = {
                "Content-Length": str(len(chunk)),
                "Content-Range": f"bytes {offset}-{end - 1}/{total_size}",
                "Content-Type": "video/mp4",
            }
            try:
                r = sess.put(upload_url, data=chunk, headers=hdrs, timeout=(25, 180))
                if r.status_code in (200, 201):
                    print(f"    Uploading {os.path.basename(fp)}: 100%")
                    return r.json()
                if r.status_code == 308:
                    rng = r.headers.get("Range", "")
                    offset = int(rng.split("-")[-1]) + 1 if "-" in rng else end
                    retries = 0
                    pct = int((offset * 100) / total_size)
                    if pct >= last_pct + 10 or pct == 100:
                        print(f"    Uploading {os.path.basename(fp)}: {pct}%")
                        last_pct = pct
                    continue
                if r.status_code in (500, 502, 503, 504):
                    raise OSError(f"Transient HTTP {r.status_code}")
                raise RuntimeError(f"Upload failed HTTP {r.status_code}: {r.text[:180]}")
            except Exception as ex:
                retries += 1
                if retries > 8:
                    raise
                wait_s = min(45, 3 * retries)
                print(f"    [DSL RESUME {retries}/8] {str(ex)[:65]} -> waiting {wait_s}s...")
                time.sleep(wait_s)
                offset, done_json = query_resume_offset(sess, upload_url, total_size)
                if done_json is not None:
                    return done_json
    raise RuntimeError("Upload loop ended without video ID.")


def set_thumbnail_requests(sess, vid, thumb_fp):
    mime = "image/png" if thumb_fp.lower().endswith(".png") else "image/jpeg"
    url = f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}&uploadType=media"
    with open(thumb_fp, "rb") as f:
        r = sess.post(url, data=f.read(), headers={"Content-Type": mime}, timeout=(20, 90))
    if r.status_code in (200, 201):
        print(f"  [CLEAN THUMB SET] {os.path.basename(thumb_fp)}")
    else:
        print(f"  [THUMB WARN] HTTP {r.status_code}: {r.text[:120]}")


def main():
    dry = "--live" not in sys.argv
    st = load_state()
    sess = get_session()

    for item in UPLOADS:
        fp = item["file"]
        if not os.path.exists(fp):
            print(f"  [SKIP] Missing {fp}")
            continue
        if item["key"] in st.get("published", {}):
            print(f"  [ALREADY LIVE] {item['key']} -> https://youtu.be/{st['published'][item['key']]}")
            continue
        if dry:
            print(f"  [DRY-RUN IRISH READY] {os.path.basename(fp)} | '{item['title']}'")
            continue
        meta = {
            "snippet": {
                "title": item["title"],
                "description": item["desc"],
                "tags": item["tags"],
                "categoryId": "28",
            },
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        resp = upload_video_requests(sess, fp, meta)
        vid = resp["id"]
        st.setdefault("published", {})[item["key"]] = vid
        save_state(st)
        print(f"  [LIVE ON YOUTUBE - IRISH] https://youtu.be/{vid} -> {item['title']}")
        if item["thumb"] and os.path.exists(item["thumb"]):
            set_thumbnail_requests(sess, vid, item["thumb"])


if __name__ == "__main__":
    main()
