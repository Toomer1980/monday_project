import json
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB_CAT = os.path.join(ROOT, "config", "master_catalog_public.json")
MAS_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")
PREV_DIR = os.path.join(ROOT, "static", "previews")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")

LUXURY_ANCHORS = [
    {
        "sku": "bespoke_4k_cinema_suite",
        "name": "Bespoke 4K Cinema 4D VFX Master Suite (Custom Brand Colors + Stems)",
        "category": "agency_luxury",
        "price_usd": 2500,
        "price": 2500,
        "one_time_usd": 2500,
        "billing": "one_time",
        "deliverable": "6 bespoke 3840x2160 4K bt709 volumetric loops + 48kHz -14 LUFS harmonic stems + exclusive client rights",
        "status": "ACTIVE",
    },
    {
        "sku": "sovereign_enterprise_retainer",
        "name": "Sovereign Enterprise Autonomous Visual & Revenue Pipeline (White-Glove)",
        "category": "agency_luxury",
        "price_usd": 5000,
        "price": 5000,
        "one_time_usd": 5000,
        "billing": "one_time",
        "deliverable": "Full custom 4K volumetric content engine, commercial licensing, and automated multi-channel monetization deployment",
        "status": "ACTIVE",
    },
]

print("=" * 78)
print(" LUXURY VALUE-LADDER MONETIZER & 8/8 RENDER PREVIEW GUARANTOR")
print("=" * 78)

# A. Ensure luxury flagship anchors exist in master catalog (Price-Quality Psychology Ladder)
if os.path.exists(PUB_CAT):
    cat = json.load(open(PUB_CAT, encoding="utf-8-sig"))
    streams = cat.get("streams") or []
    existing_skus = {str(s.get("sku") or "").lower() for s in streams}
    added = 0
    for item in LUXURY_ANCHORS:
        if item["sku"].lower() not in existing_skus:
            streams.append(item)
            added += 1
            print(f"  [LUXURY ANCHOR+] Added {item['sku']} (${item['price_usd']:,}) -> {item['name']}")
    cat["streams"] = streams
    cat["total_skus"] = len(streams)
    with open(PUB_CAT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cat, f, indent=2)
    os.makedirs(os.path.dirname(MAS_CAT), exist_ok=True)
    shutil.copy2(PUB_CAT, MAS_CAT)
    print(f"  [CATALOG SYNC] TotalSKUs={len(streams)} | LuxuryAnchorsAdded={added}")

# B. Ensure all 8 Render storefront previews exist locally in static/previews/ as crisp JPGs
os.makedirs(PREV_DIR, exist_ok=True)
needed_imgs = ["CDX-001.jpg", "CDX-002.jpg", "CDX-003.jpg", "CDX-004.jpg", "CDX-005.jpg", "CDX-006.jpg", "vault_ep06.jpg", "vault_ep07.jpg"]
try:
    from PIL import Image
except ImportError:
    Image = None

if Image is not None:
    for ep, src_name, dst_name in [
        ("ep06", "Week_06_Sovereign_Alignment_THUMB.png", "vault_ep06.jpg"),
        ("ep07", "Week_07_Sovereign_Alignment_THUMB.png", "vault_ep07.jpg"),
    ]:
        dst_fp = os.path.join(PREV_DIR, dst_name)
        src_fp = os.path.join(THUMB_DIR, src_name)
        if not os.path.exists(dst_fp) and os.path.exists(src_fp):
            Image.open(src_fp).convert("RGB").save(dst_fp, "JPEG", quality=92)
            print(f"  [PREVIEW BUILT] Generated {dst_name} from 4K thumbnail")

present = [fn for fn in needed_imgs if os.path.exists(os.path.join(PREV_DIR, fn))]
print(f"  [LOCAL PREVIEWS] Present={len(present)}/8 -> {present}")
print("=" * 78)
