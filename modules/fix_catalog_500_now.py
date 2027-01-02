import copy
import importlib
import json
import os
import shutil
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB_CAT = os.path.join(ROOT, "config", "master_catalog_public.json")
MAS_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")
LUXURY_SKUS = {"bespoke_4k_cinema_suite", "sovereign_enterprise_retainer"}

print("=" * 78)
print(" [1/4] REPAIRING /catalog HTTP 500 & NORMALIZING ALL 118 SKU SCHEMAS")
print("=" * 78)

cat = json.load(open(PUB_CAT, encoding="utf-8-sig"))
streams = cat.get("streams") or []

# Use an existing proven B2B/core SKU as the exact schema blueprint
template_sku = None
for s in streams:
    if str(s.get("sku") or "").lower() == "animation_studio_4d_pack":
        template_sku = copy.deepcopy(s)
        break
if template_sku is None:
    for s in streams:
        if str(s.get("sku") or "").lower() not in LUXURY_SKUS:
            template_sku = copy.deepcopy(s)
            break

valid_cats = {s.get("category") for s in streams if str(s.get("sku") or "").lower() not in LUXURY_SKUS and s.get("category")}
ref_cat = template_sku.get("category") if template_sku else (sorted(valid_cats)[0] if valid_cats else "core")
print(f"  [SCHEMA REF] TemplateSKU={template_sku.get('sku') if template_sku else 'NONE'} | ValidCategory='{ref_cat}' | Keys={sorted(template_sku.keys()) if template_sku else []}")

luxury_overrides = {
    "bespoke_4k_cinema_suite": {
        "sku": "bespoke_4k_cinema_suite",
        "name": "Bespoke 4K Cinema 4D VFX Master Suite",
        "title": "Bespoke 4K Cinema 4D VFX Master Suite",
        "description": "6 bespoke 3840x2160 4K bt709 volumetric loops in custom brand colors + 48kHz -14 LUFS harmonic stems + exclusive commercial rights.",
        "tagline": "Custom 4K bt709 volumetric brand suite with exclusive client rights.",
        "price_usd": 2500,
        "price": 2500,
        "one_time_usd": 2500,
        "category": ref_cat,
    },
    "sovereign_enterprise_retainer": {
        "sku": "sovereign_enterprise_retainer",
        "name": "Sovereign Enterprise Autonomous Visual Pipeline",
        "title": "Sovereign Enterprise Autonomous Visual Pipeline",
        "description": "White-glove custom 4K volumetric content engine, full commercial licensing, and automated multi-channel monetization deployment.",
        "tagline": "Full custom 4K visual engine & automated multi-channel monetization.",
        "price_usd": 5000,
        "price": 5000,
        "one_time_usd": 5000,
        "category": ref_cat,
    },
}

fixed_streams = []
for s in streams:
    sk = str(s.get("sku") or "").lower()
    if sk in luxury_overrides and template_sku is not None:
        item = copy.deepcopy(template_sku)
        for k, v in luxury_overrides[sk].items():
            if k in item or k in ("sku", "name", "title", "description", "price_usd", "price", "one_time_usd", "category"):
                item[k] = v
        # Keep numeric price fields synced if template uses monthly_usd/etc.
        if "monthly_usd" in item and not item.get("one_time_usd"):
            item["monthly_usd"] = 0
        fixed_streams.append(item)
        print(f"  [NORMALIZED] {sk} -> category='{item.get('category')}', price=${item.get('price_usd')}")
    else:
        if template_sku is not None:
            for k, v in template_sku.items():
                if k not in s:
                    s[k] = "" if isinstance(v, str) else ([] if isinstance(v, list) else ({} if isinstance(v, dict) else (False if isinstance(v, bool) else 0)))
        fixed_streams.append(s)

cat["streams"] = fixed_streams
cat["total_skus"] = len(fixed_streams)
with open(PUB_CAT, "w", encoding="utf-8", newline="\n") as f:
    json.dump(cat, f, indent=2)
os.makedirs(os.path.dirname(MAS_CAT), exist_ok=True)
shutil.copy2(PUB_CAT, MAS_CAT)

# Test live Flask routes locally with exceptions propagated so we catch ANY hidden 500 before pushing
sys.path.insert(0, ROOT)
mod = importlib.import_module("modules.revenue_streams_hub")
mod.app.config["TESTING"] = True
mod.app.config["PROPAGATE_EXCEPTIONS"] = True
tc = mod.app.test_client()

for route in ("/", "/catalog", "/api/streams/status", "/previews/CDX-001.jpg", "/previews/vault_ep06.jpg"):
    try:
        resp = tc.get(route)
        extra = ""
        if route == "/catalog":
            html = resp.get_data(as_text=True)
            extra = f" | Len={len(html)} | V4Hero={'SOVEREIGN_VISUAL_UPGRADE_V4' in html}"
        print(f"  [LOCAL TEST] {route:<26} -> HTTP {resp.status_code}{extra}")
        if resp.status_code != 200:
            print(f"  [FAIL] {route} returned HTTP {resp.status_code}")
            sys.exit(2)
    except Exception:
        print(f"  [TRACEBACK ON {route}]")
        traceback.print_exc()
        sys.exit(1)

print("  [PASS] All local storefront routes verified HTTP 200!")
