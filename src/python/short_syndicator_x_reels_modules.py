import json
import os
import sys
import time
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

OUT_DIR = os.path.join(ROOT, "deliverables", "syndication_ready")
STATE_FP = os.path.join(ROOT, "data", "syndication_published_state.json")
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
TOK_FP = os.path.join(ROOT, "config", "x_oauth2_token.json")
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"

POSTS = [
    ("CDX-001", "Only 144 will ever exist. CDX-001 [S.T.F.U.A.M.Y.O.F.B.] ($28) ? Before observation, every symbol holds infinite states.\nClaim 1-click -> " + BASE_CAT + "?sku=CDX-001&src=x_codex #SacredGeometry #4DArt #Streetwear"),
    ("CDX-002", "Capped at 233 units. CDX-002 [W.I.T.A.F.I.W.W.P.] ($29) ? Until a boundary folds flat ink across space.\nClaim -> " + BASE_CAT + "?sku=CDX-002&src=x_codex #Fibonacci #OracleSystems #Drop"),
    ("CDX-003", "Turning silent geometry into a living signal. CDX-003 ($31, Cap 377) is LIVE.\nClaim -> " + BASE_CAT + "?sku=CDX-003&src=x_codex #4D #Design #OracleSystems"),
    ("CDX-004", "CDX-004 [T.M.C.H.B.A.F.E.] ($34, Cap 610) ? Travels through time at the speed of recognition.\nClaim -> " + BASE_CAT + "?sku=CDX-004&src=x_codex #CodexDrop #OracleSystems"),
    ("CDX-005", "CDX-005 [I.J.W.T.G.T.F.H.] ($39, Cap 987) ? Inverting surface and meaning on one continuous edge.\nClaim -> " + BASE_CAT + "?sku=CDX-005&src=x_codex #Mobius #4DArt"),
    ("CDX-006", "Final Fibonacci Apex Edition: CDX-006 ($47, Cap 1597) ? Where the observer creates the code.\nClaim -> " + BASE_CAT + "?sku=CDX-006&src=x_codex #OracleSystems"),
    ("VFX-4K", "Rendered a native 3840x2160 volumetric 4D tesseract + 432Hz harmonic master on local GPU. Watch it live: https://youtu.be/GB62pokYJSs\nStudio Pack ($499): " + BASE_CAT + "?sku=animation_studio_4d_pack&src=x_vfx #4KVFX #MotionDesign"),
    ("TAROT-00", "Stop scrolling if this 432Hz frequency found you. 0 // THE FOOL ? A bold reset unlocks an opening this week.\nCollector Drops -> " + BASE_CAT + "?cat=merch&src=x_tarot #Tarot #432Hz"),
]


def get_x_oauth2_token():
    try:
        from modules.x_oauth2_client import get_valid_access_token
        return get_valid_access_token()
    except Exception:
        if os.path.exists(TOK_FP):
            return (json.load(open(TOK_FP, encoding="utf-8-sig")).get("access_token") or "").strip()
    return ""


def main():
    publish = "--publish" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    tok = get_x_oauth2_token()
    posted = 0

    if publish and tok:
        for key, text in POSTS:
            rec = state.get(key) or {}
            if rec.get("x_id"):
                continue
            r = requests.post(
                "https://api.x.com/2/tweets",
                headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                json={"text": text[:280]},
                timeout=20,
            )
            if r.status_code in (200, 201):
                tid = (r.json().get("data") or {}).get("id", "")
                rec["x_id"] = tid
                rec["x_url"] = f"https://x.com/i/web/status/{tid}"
                rec["ts_utc"] = datetime.now(timezone.utc).isoformat()
                state[key] = rec
                posted += 1
                print(f"  [X LIVE POSTED] {key} -> {rec['x_url']}")
                break
            else:
                print(f"  [X WARN] {key} HTTP {r.status_code}: {r.text[:140]}")
                break
        with open(STATE_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(state, f, indent=2)

    print(f"[SYNDICATOR] Queue={len(POSTS)} | X_OAuth2_Ready={bool(tok)} (Posted={posted})")


if __name__ == "__main__":
    main()
