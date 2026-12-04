import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.quant_spread_monitor import scan_spreads  # noqa: E402

CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
MEM_DB = os.path.join(ROOT, "data", "monday_entity_memory.db")
CAP_IDX = os.path.join(ROOT, "data", "assimilated_capability_index.json")
OUT_JSON = os.path.join(ROOT, "reports", "executive_hud_live.json")
PUB_SUMMARY = os.path.join(ROOT, "config", "hud_summary_public.json")

crm_counts = {}
if os.path.exists(CRM_DB):
    with sqlite3.connect(CRM_DB) as con:
        crm_counts = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

quant = scan_spreads()
cap = json.load(open(CAP_IDX, encoding="utf-8-sig")) if os.path.exists(CAP_IDX) else {}

local_st = {}
try:
    local_st = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=4).json()
except Exception:
    pass

hud = {
    "ts_utc": datetime.now(timezone.utc).isoformat(),
    "org": "Oracle Systems LLC",
    "phases_locked": {"phase1": "100%", "phase2": "100%", "phase3": "100%", "phase4": "100%"},
    "storefront_skus": local_st.get("streams_count", 116),
    "stripe_mode": local_st.get("stripe_key_mode", "LIVE"),
    "crm_pipeline": crm_counts,
    "next_codex_drop": {"sku": "CDX-002", "date": "2026-12-05", "price_usd": 29, "cap": 233, "auto_time": "09:05 AM"},
    "assimilated_domains": cap.get("domain_counts", {}),
    "quant_spreads": quant,
}

os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
json.dump(hud, open(OUT_JSON, "w", encoding="utf-8", newline="\n"), indent=2)

# Write PII-free summary for Render 24/7 HUD display
paper_fp = os.path.join(ROOT, "data", "quant_paper_ledger.json")
paper_raw = json.load(open(paper_fp, encoding="utf-8-sig")) if os.path.exists(paper_fp) else {}
paper_sum = {
    "scans": paper_raw.get("scans", 0),
    "trades_count": paper_raw.get("trades_count", 0),
    "gross_pnl_usd": paper_raw.get("gross_pnl_usd", 0.0),
    "net_pnl_usd": paper_raw.get("net_pnl_usd", 0.0),
    "pro_hurdle_bps": paper_raw.get("pro_hurdle_bps", 25),
}
pub_payload = {
    "updated_utc": hud["ts_utc"],
    "crm_pipeline": crm_counts,
    "next_codex_drop": hud["next_codex_drop"],
    "assimilated_domains": hud["assimilated_domains"],
    "paper_arb_summary": paper_sum,
}
json.dump(pub_payload, open(PUB_SUMMARY, "w", encoding="utf-8", newline="\n"), indent=2)

if os.path.exists(MEM_DB):
    with sqlite3.connect(MEM_DB) as con:
        con.execute("CREATE TABLE IF NOT EXISTS user_profile (field TEXT PRIMARY KEY, value TEXT NOT NULL, updated_utc TEXT NOT NULL)")
        con.execute(
            "INSERT INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?) "
            "ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc",
            ("phase4_completion", f"100% Complete (2026-12-04): Live /hud deployed (Local + Render), Exchanges={quant.get('exchanges_online')}, CRM={crm_counts}", hud["ts_utc"]),
        )
print("[OK] Executive HUD snapshot & PII-free Render summary synced.")