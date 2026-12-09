import json
import os
import sys
import time
from datetime import datetime, timezone
import requests

D = chr(36)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.x_oauth2_client import is_x_oauth2_ready, post_tweet_oauth2  # noqa: E402

ENV_FP = os.path.join(ROOT, ".env")
OUT_DIR = os.path.join(ROOT, "deliverables", "syndication_ready")
STATE_FP = os.path.join(ROOT, "data", "syndication_published_state.json")
CODEX_DIR = os.path.join(ROOT, "deliverables", "codex_launch")
TAROT_DIR = os.path.join(ROOT, "deliverables", "tarot_shorts")
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"

CODEX_META = [
    ("CDX-001", "2026-12-04", 144, D + "28", "S.T.F.U.A.M.Y.O.F.B.", "Before observation, every symbol holds infinite states."),
    ("CDX-002", "2026-12-05", 233, D + "29", "W.I.T.A.F.I.W.W.P.", "Until a boundary folds flat ink across space."),
    ("CDX-003", "2026-12-06", 377, D + "31", "D.F.W.M.A.I.W.F.W.Y.", "Turning silent geometry into a living signal."),
    ("CDX-004", "2026-12-08", 610, D + "34", "T.M.C.H.B.A.F.E.", "That travels through time at the speed of recognition."),
    ("CDX-005", "2026-12-11", 987, D + "39", "I.J.W.T.G.T.F.H.", "Inverting surface and meaning on a single continuous edge."),
    ("CDX-006", "2026-12-16", 1597, D + "47", "I.D.K.W.T.F.I.D.", "Where the observer creates the code and resets the loop."),
]


def load_env(name):
    v = os.environ.get(name, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == name:
                    return val.strip().strip('"').strip("'")
    return ""


def publish_ig_reel(caption, public_video_url):
    ig_id, ig_tok = load_env("IG_USER_ID"), load_env("IG_ACCESS_TOKEN")
    if not (ig_id and ig_tok and public_video_url):
        return {"ok": False, "status": "MISSING_IG_KEYS_OR_PUBLIC_URL"}
    r1 = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media",
        data={"media_type": "REELS", "video_url": public_video_url, "caption": caption[:2100], "access_token": ig_tok},
        timeout=25,
    )
    if r1.status_code != 200 or not r1.json().get("id"):
        return {"ok": False, "status": f"CONTAINER_HTTP_{r1.status_code}", "err": r1.text[:140]}
    cid = r1.json()["id"]
    time.sleep(8)
    r2 = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
        data={"creation_id": cid, "access_token": ig_tok},
        timeout=25,
    )
    if r2.status_code == 200:
        return {"ok": True, "media_id": r2.json().get("id", "")}
    return {"ok": False, "status": f"PUBLISH_HTTP_{r2.status_code}", "err": r2.text[:140]}


def build_packets():
    packets = []
    for sku, dt, cap, price, code, line in CODEX_META:
        mp4s = [f for f in (os.listdir(CODEX_DIR) if os.path.isdir(CODEX_DIR) else []) if sku.replace("-", "") in f.upper() or sku in f.upper()]
        vid_path = os.path.join(CODEX_DIR, mp4s[0]) if mp4s else ""
        packets.append({
            "key": sku, "drop_date": dt, "video_file": vid_path,
            "x_post": f"{sku} [{code}] LIVE ({price}, Cap {cap}). {line}\nClaim 1-click -> {BASE_CAT}?sku={sku}&src=x_codex #CodexDrop #OracleSystems",
            "ig_reels_caption": f"{sku} // {code}\n{line}\nStrictly capped at {cap} units ({price}).\nLink in bio -> {BASE_CAT}?sku={sku}&src=ig_codex\n#Reels #4DArt #OracleSystems",
            "tiktok_caption": f"Only {cap} units exist. {sku} [{code}] - {line} {BASE_CAT}?sku={sku}&src=tt_codex #Codex #4D",
        })
    for fn in sorted([f for f in (os.listdir(TAROT_DIR) if os.path.isdir(TAROT_DIR) else []) if f.endswith(".mp4")]):
        k = fn.replace(".mp4", "")
        packets.append({
            "key": k, "drop_date": datetime.now().strftime("%Y-%m-%d"), "video_file": os.path.join(TAROT_DIR, fn),
            "x_post": f"432Hz 4D Oracle Tarot Transmission. Stay in the light and you'll be alright.\nMerch & Decks -> {BASE_CAT}?cat=merch&src=x_tarot #Tarot #432Hz",
            "ig_reels_caption": f"4D Oracle Tarot Alignment (432Hz).\nStay in the light and you'll be alright.\nShop -> {BASE_CAT}?cat=merch&src=ig_tarot #TarotReading #432Hz",
            "tiktok_caption": f"432Hz Tarot Alignment. Stay in the light. {BASE_CAT}?cat=merch&src=tt_tarot #TarotTok #432Hz",
        })
    return packets


def main():
    publish = "--publish" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    packets = build_packets()
    out_fp = os.path.join(OUT_DIR, "syndication_packets_x_reels_tiktok.json")
    json.dump({"ts_utc": datetime.now(timezone.utc).isoformat(), "count": len(packets), "packets": packets},
              open(out_fp, "w", encoding="utf-8", newline="\n"), indent=2)

    x_ready = is_x_oauth2_ready()
    ig_ready = bool(load_env("IG_USER_ID") and load_env("IG_ACCESS_TOKEN"))
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    x_posted, ig_posted = 0, 0
    today = datetime.now().strftime("%Y-%m-%d")

    if publish and (x_ready or ig_ready):
        for pkt in packets:
            k = pkt["key"]
            if pkt["drop_date"] > today:
                continue
            rec = state.get(k) or {}
            if x_ready and not rec.get("x_id") and x_posted < 1:
                xr = post_tweet_oauth2(pkt["x_post"])
                if xr.get("ok"):
                    rec["x_id"], rec["x_url"] = xr["tweet_id"], xr["url"]
                    x_posted += 1
                    print(f"  [X LIVE POSTED] {k} -> {xr['url']}")
                else:
                    print(f"  [X POST ERR]    {k} -> {xr}")
                    if xr.get("status") == "HTTP_402":
                        print("  [X PAUSED]      Add credits at https://console.x.com -> Billing -> Credits")
                        x_ready = False
            if ig_ready and not rec.get("ig_id") and ig_posted < 1 and load_env("IG_VIDEO_BASE_URL") and pkt["video_file"]:
                pub_u = load_env("IG_VIDEO_BASE_URL").rstrip("/") + "/" + os.path.basename(pkt["video_file"])
                igr = publish_ig_reel(pkt["ig_reels_caption"], pub_u)
                if igr.get("ok"):
                    rec["ig_id"] = igr["media_id"]
                    ig_posted += 1
            if rec:
                state[k] = rec
        json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    print(f"[SYNDICATOR] Bundles={len(packets)} | X_OAuth2_Ready={x_ready} (Posted={x_posted}) | IG_API_Ready={ig_ready} (Posted={ig_posted})")


if __name__ == "__main__":
    main()
