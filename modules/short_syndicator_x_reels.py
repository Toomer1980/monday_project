import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
import urllib.parse
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
OUT_DIR = os.path.join(ROOT, "deliverables", "syndication_ready")
STATE_FP = os.path.join(ROOT, "data", "syndication_published_state.json")
CODEX_DIR = os.path.join(ROOT, "deliverables", "codex_launch")
TAROT_DIR = os.path.join(ROOT, "deliverables", "tarot_shorts")
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"

CODEX_META = [
    ("CDX-001", "2026-12-04", 144, "$28", "S.T.F.U.A.M.Y.O.F.B.", "Before observation, every symbol holds infinite states."),
    ("CDX-002", "2026-12-05", 233, "$29", "W.I.T.A.F.I.W.W.P.", "Until a boundary folds flat ink across space."),
    ("CDX-003", "2026-12-06", 377, "$31", "D.F.W.M.A.I.W.F.W.Y.", "Turning silent geometry into a living signal."),
    ("CDX-004", "2026-12-08", 610, "$34", "T.M.C.H.B.A.F.E.", "That travels through time at the speed of recognition."),
    ("CDX-005", "2026-12-11", 987, "$39", "I.J.W.T.G.T.F.H.", "Inverting surface and meaning on a single continuous edge."),
    ("CDX-006", "2026-12-16", 1597, "$47", "I.D.K.W.T.F.I.D.", "Where the observer creates the code and resets the loop."),
]


def load_env(name: str) -> str:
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


def _pct(s: str) -> str:
    return urllib.parse.quote(str(s), safe="~-._")


def post_to_x_v2(text: str) -> dict:
    ck, cs = load_env("X_API_KEY"), load_env("X_API_SECRET")
    at, ats = load_env("X_ACCESS_TOKEN"), load_env("X_ACCESS_SECRET")
    if not (ck and cs and at and ats):
        return {"ok": False, "status": "MISSING_X_KEYS"}

    url = "https://api.x.com/2/tweets"
    oauth_params = {
        "oauth_consumer_key": ck,
        "oauth_nonce": secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": at,
        "oauth_version": "1.0",
    }
    param_str = "&".join(f"{_pct(k)}={_pct(v)}" for k, v in sorted(oauth_params.items()))
    base_str = f"POST&{_pct(url)}&{_pct(param_str)}"
    sig_key = f"{_pct(cs)}&{_pct(ats)}".encode("utf-8")
    sig = base64.b64encode(hmac.new(sig_key, base_str.encode("utf-8"), hashlib.sha1).digest()).decode("ascii")
    oauth_params["oauth_signature"] = sig
    auth_hdr = "OAuth " + ", ".join(f'{_pct(k)}="{_pct(v)}"' for k, v in sorted(oauth_params.items()))

    r = requests.post(url, headers={"Authorization": auth_hdr, "Content-Type": "application/json"}, json={"text": text[:280]}, timeout=20)
    if r.status_code in (200, 201):
        tid = (r.json().get("data") or {}).get("id", "")
        return {"ok": True, "tweet_id": tid, "url": f"https://x.com/i/web/status/{tid}"}
    return {"ok": False, "status": f"HTTP_{r.status_code}", "err": r.text[:140]}


def publish_ig_reel(caption: str, public_video_url: str) -> dict:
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
            "tiktok_caption": f"Only {cap} units exist. {sku} [{code}] — {line} {BASE_CAT}?sku={sku}&src=tt_codex #Codex #4D",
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

    x_ready = bool(load_env("X_API_KEY") and load_env("X_API_SECRET") and load_env("X_ACCESS_TOKEN") and load_env("X_ACCESS_SECRET"))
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
                xr = post_to_x_v2(pkt["x_post"])
                if xr.get("ok"):
                    rec["x_id"] = xr["tweet_id"]
                    rec["x_url"] = xr["url"]
                    x_posted += 1
                    print(f"  [X LIVE POSTED] {k} -> {xr['url']}")
            if ig_ready and not rec.get("ig_id") and ig_posted < 1 and load_env("IG_VIDEO_BASE_URL") and pkt["video_file"]:
                pub_u = load_env("IG_VIDEO_BASE_URL").rstrip("/") + "/" + os.path.basename(pkt["video_file"])
                igr = publish_ig_reel(pkt["ig_reels_caption"], pub_u)
                if igr.get("ok"):
                    rec["ig_id"] = igr["media_id"]
                    ig_posted += 1
                    print(f"  [IG REEL LIVE]  {k} -> id={igr['media_id']}")
            if rec:
                state[k] = rec
        json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    print(f"[SYNDICATOR] Bundles={len(packets)} | X_API_Ready={x_ready} (Posted={x_posted}) | IG_API_Ready={ig_ready} (Posted={ig_posted})")


if __name__ == "__main__":
    main()