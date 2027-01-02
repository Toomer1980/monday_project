import importlib
import json
import os
import shutil
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB_CAT = os.path.join(ROOT, "config", "master_catalog_public.json")
MAS_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")

FIXES = {
    "bespoke_4k_cinema_suite": {
        "name": "Bespoke 4K Cinema 4D VFX Master Suite",
        "badge": "FLAGSHIP 4K",
        "desc": "6 bespoke 3840x2160 4K BT.709 volumetric loops rendered in your custom brand hex colors + 48kHz -14 LUFS harmonic stems + exclusive commercial rights.",
        "price_cents": 250000,
        "price_usd": 2500,
        "price": 2500,
        "one_time_usd": 2500,
    },
    "sovereign_enterprise_retainer": {
        "name": "Sovereign Enterprise Autonomous Visual Pipeline",
        "badge": "WHITE-GLOVE",
        "desc": "White-glove custom 4K volumetric content engine, full commercial studio licensing, and automated multi-channel monetization deployment.",
        "price_cents": 500000,
        "price_usd": 5000,
        "price": 5000,
        "one_time_usd": 5000,
    },
}

cat = json.load(open(PUB_CAT, encoding="utf-8-sig"))
streams = cat.get("streams") or []
updated = 0

for s in streams:
    sk = str(s.get("sku") or "").lower()
    if sk in FIXES:
        s.update(FIXES[sk])
        updated += 1
        print(f"  [LOCKED] {sk:<30} | price_cents={s['price_cents']} (${s['price_cents']/100:,.2f}) | badge={s['badge']}")

cat["streams"] = streams
cat["total_skus"] = len(streams)
with open(PUB_CAT, "w", encoding="utf-8", newline="\n") as f:
    json.dump(cat, f, indent=2)
os.makedirs(os.path.dirname(MAS_CAT), exist_ok=True)
shutil.copy2(PUB_CAT, MAS_CAT)

# Verify locally via Flask test client (zero dummy Stripe sessions created)
sys.path.insert(0, ROOT)
mod = importlib.import_module("modules.revenue_streams_hub")
tc = mod.app.test_client()
r = tc.get("/catalog")
html = r.get_data(as_text=True)
has_2500 = ("2,500" in html or "$2500" in html)
has_5000 = ("5,000" in html or "$5000" in html)
print(f"  [LOCAL /catalog] HTTP {r.status_code} | UpdatedSKUs={updated}/2 | Shows_$2500={has_2500} | Shows_$5000={has_5000}")

if os.path.exists(CRM_DB):
    with sqlite3.connect(CRM_DB) as con:
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
    print(f"  [B2B CRM] Stages={stages}")
