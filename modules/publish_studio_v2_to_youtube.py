import json
import os
import sys
import time
import httplib2
import google_auth_httplib2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
STUDIO_DIR = os.path.join(ROOT, "deliverables", "studio_4k_v1")
STATE_FP = os.path.join(ROOT, "data", "studio_v2_yt_published.json")

# PERMANENTLY LOCKED TO IRISH FEMALE VOICE (en-IE-EmilyNeural)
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


def upload_resumable_dsl_safe(yt, body, fp):
    # 2 MB chunks prevent Frontier DSL socket read timeouts
    media = MediaFileUpload(fp, mimetype="video/mp4", resumable=True, chunksize=2 * 1024 * 1024)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    retries = 0
    while resp is None:
        try:
            status, resp = req.next_chunk()
            retries = 0
            if status:
                print(f"    Uploading {os.path.basename(fp)}: {int(status.progress() * 100)}%")
        except (TimeoutError, OSError, HttpError) as ex:
            retries += 1
            if retries > 6:
                raise
            wait_s = min(60, 4 * (2 ** (retries - 1)))
            print(f"    [DSL RETRY {retries}/6] Transient stall ({str(ex)[:70]}) -> sleeping {wait_s}s...")
            time.sleep(wait_s)
    return resp


def main():
    dry = "--live" not in sys.argv
    st = load_state()
    td = json.load(open(YT_TOK, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=td.get("client_id"), client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    c.refresh(Request())
    td["token"] = c.token
    with open(YT_TOK, "w", encoding="utf-8", newline="\n") as f:
        json.dump(td, f, indent=2)

    authed_http = google_auth_httplib2.AuthorizedHttp(c, http=httplib2.Http(timeout=180))
    yt = build("youtube", "v3", http=authed_http)

    for item in UPLOADS:
        fp = item["file"]
        if not os.path.exists(fp):
            print(f"  [SKIP] Missing {fp}")
            continue
        if item["key"] in st.get("published", {}):
            print(f"  [ALREADY LIVE] {item['key']} -> https://youtu.be/{st['published'][item['key']]}")
            continue
        if dry:
            print(f"  [DRY-RUN IRISH READY] {os.path.basename(fp)} | Title='{item['title']}' ({len(item['title'])} chars)")
            continue
        body = {
            "snippet": {
                "title": item["title"],
                "description": item["desc"],
                "tags": item["tags"],
                "categoryId": "28",
            },
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        resp = upload_resumable_dsl_safe(yt, body, fp)
        vid = resp["id"]
        st.setdefault("published", {})[item["key"]] = vid
        save_state(st)
        print(f"  [LIVE ON YOUTUBE - IRISH] https://youtu.be/{vid} -> {item['title']}")
        if item["thumb"] and os.path.exists(item["thumb"]):
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(item["thumb"])).execute()
            print(f"  [CLEAN THUMB SET] {os.path.basename(item['thumb'])}")
    if dry:
        print("  [TIP] Run: python modules\\publish_studio_v2_to_youtube.py --live")


if __name__ == "__main__":
    main()
