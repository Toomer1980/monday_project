import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.publish_studio_v2_to_youtube import get_session, set_thumbnail_requests, upload_video_requests
from modules.rebuild_5_tarot_vault_irish_4k import EPISODES, THUMB_DIR, VAULT_DIR

STATE_FP = os.path.join(ROOT, "data", "vault_irish_v2_published.json")


def load_st():
    if os.path.exists(STATE_FP):
        try:
            return json.load(open(STATE_FP, encoding="utf-8-sig"))
        except Exception:
            pass
    return {"published": {}}


def save_st(st):
    os.makedirs(os.path.dirname(STATE_FP), exist_ok=True)
    with open(STATE_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, indent=2)


def main():
    live = "--live" in sys.argv
    max_n = 1
    for i, a in enumerate(sys.argv):
        if a == "--count" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            max_n = int(sys.argv[i + 1])

    st = load_st()
    sess = get_session() if live else None
    sent = 0

    for mp4_name, thumb_name, hz, hue, title, _ in EPISODES:
        if mp4_name in st.get("published", {}):
            print(f"  [ALREADY LIVE] {mp4_name} -> https://youtu.be/{st['published'][mp4_name]}")
            continue
        fp = os.path.join(VAULT_DIR, mp4_name)
        th = os.path.join(THUMB_DIR, thumb_name)
        if not os.path.exists(fp):
            print(f"  [MISSING] {mp4_name} -- run rebuild_5_tarot_vault_irish_4k.py first.")
            continue
        if not live:
            print(f"  [DRY-RUN READY] {mp4_name} ({round(os.path.getsize(fp)/1048576,1)} MB) | '{title}' ({len(title)} chars)")
            continue
        if sent >= max_n:
            break
        meta = {
            "snippet": {
                "title": title,
                "description": (
                    f"{title} ? real-time 4D stereographic liquid-obsidian & molten gold geometry with warm Irish voice-reactive {int(hz)}Hz harmonic mastering.\n\n"
                    "Interactive 4D Stage & 4K VFX Packs ($49-$499):\n"
                    "https://sovereigncore-gateway.onrender.com/catalog?utm_source=youtube_vault&utm_campaign=irish_v2\n\n"
                    "Limited Fibonacci Codex Streetwear (10% OFF with code APEX10):\n"
                    "https://d71auv-1c.myshopify.com/?utm_source=youtube_vault&utm_campaign=apex10\n\n"
                    "Comment which two colors you want folded next! #4K #4DGeometry #GLSL #VisualArt"
                ),
                "tags": ["4K", "4D geometry", f"{int(hz)}Hz", "GLSL shader", "Oracle Systems", "generative art"],
                "categoryId": "28",
            },
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
        resp = upload_video_requests(sess, fp, meta)
        vid = resp["id"]
        st.setdefault("published", {})[mp4_name] = vid
        save_st(st)
        print(f"  [LIVE ON YOUTUBE] https://youtu.be/{vid} -> {title}")
        if os.path.exists(th):
            set_thumbnail_requests(sess, vid, th)
        sent += 1


if __name__ == "__main__":
    main()
