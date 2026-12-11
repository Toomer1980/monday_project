import json
import os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "deliverables", "syndication_ready")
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


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    packets = []
    for sku, dt, cap, price, code, line in CODEX_META:
        mp4s = [f for f in (os.listdir(CODEX_DIR) if os.path.isdir(CODEX_DIR) else []) if sku.replace("-", "") in f.upper() or sku in f.upper()]
        vid_path = os.path.join(CODEX_DIR, mp4s[0]) if mp4s else ""
        pkt = {
            "sku": sku, "drop_date": dt, "video_file": vid_path,
            "x_post": f"{sku} [{code}] LIVE ({price}, Cap {cap}). {line}\nClaim 1-click -> {BASE_CAT}?sku={sku}&src=x_codex #CodexDrop #OracleSystems",
            "ig_reels_caption": f"{sku} // {code}\n{line}\nStrictly capped at {cap} units ({price}).\nLink in bio -> {BASE_CAT}?sku={sku}&src=ig_codex\n#Reels #4DArt #OracleSystems #StreetwearDrop",
            "tiktok_caption": f"Only {cap} units exist. {sku} [{code}] — {line} {BASE_CAT}?sku={sku}&src=tt_codex #Codex #4D #OracleSystems",
        }
        packets.append(pkt)

    tarot_mp4s = sorted([f for f in (os.listdir(TAROT_DIR) if os.path.isdir(TAROT_DIR) else []) if f.endswith(".mp4")])
    for fn in tarot_mp4s:
        packets.append({
            "sku": fn.replace(".mp4", ""), "video_file": os.path.join(TAROT_DIR, fn),
            "x_post": f"432Hz 4D Oracle Tarot Transmission. Stay in the light and you'll be alright.\nShop Merch & Collector Decks -> {BASE_CAT}?cat=merch&src=x_tarot #Tarot #432Hz",
            "ig_reels_caption": f"4D Oracle Tarot Alignment (432Hz).\nStay in the light and you'll be alright.\nCollector Decks & Merch -> {BASE_CAT}?cat=merch&src=ig_tarot #TarotReading #432Hz #OracleSystems",
            "tiktok_caption": f"Stop scrolling if this found you. 432Hz Tarot Alignment. Stay in the light. {BASE_CAT}?cat=merch&src=tt_tarot #TarotTok #432Hz",
        })

    out_fp = os.path.join(OUT_DIR, "syndication_packets_x_reels_tiktok.json")
    json.dump({"ts_utc": datetime.now(timezone.utc).isoformat(), "count": len(packets), "packets": packets},
              open(out_fp, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[SHORT SYNDICATOR READY] Packaged {len(packets)} X / Reels / TikTok bundles with ?src= tracking -> {out_fp}")


if __name__ == "__main__":
    main()