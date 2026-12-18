import json
import os
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
MAP_FP = os.path.join(ROOT, "data", "printify_sku_map.json")
SIZES = ["S", "M", "L", "XL", "2XL"]


def load_env(key):
    v = os.environ.get(key, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == key:
                    return val.strip().strip('"').strip("'")
    return ""


def parse_size_from_title(vtitle):
    parts = [p.strip().upper() for p in str(vtitle or "").replace("/", "|").split("|")]
    for sz in SIZES:
        if sz in parts:
            return sz
    for sz in ("2XL", "XL", "S", "M", "L"):
        if str(vtitle or "").upper().endswith(" " + sz) or str(vtitle or "").upper() == sz:
            return sz
    return ""


def main():
    apply_fix = "--apply-skus" in sys.argv
    print("=" * 74)
    print(" PRINTIFY SHOP 30053223 vs. TIKTOK SELLER SKU ALIGNMENT AUDIT")
    print("=" * 74)

    tok = load_env("PRINTIFY_API_TOKEN")
    if not tok:
        print("  [ABORT] PRINTIFY_API_TOKEN missing in .env")
        return
    hdrs = {"Authorization": f"Bearer {tok}", "User-Agent": "OracleSystems-SovereignCore/1.0"}

    shops = requests.get("https://api.printify.com/v1/shops.json", headers=hdrs, timeout=20).json()
    if not isinstance(shops, list) or not shops:
        print(f"  [ABORT] Unexpected /shops.json response: {str(shops)[:140]}")
        return

    shop = shops[0]
    shop_id = str(shop.get("id"))
    print(f"  [SHOP] ID={shop_id} | Title={shop.get('title')} | Channel={shop.get('sales_channel')}")

    # Fetch products safely using limit=10 pagination (Printify v1 rejects some high limit values with 404/422)
    products = []
    for page in range(1, 10):
        r = requests.get(f"https://api.printify.com/v1/shops/{shop_id}/products.json", params={"limit": 10, "page": page}, headers=hdrs, timeout=20)
        if r.status_code != 200:
            print(f"  [INFO] /products.json page={page} HTTP {r.status_code}: {r.text[:120]}")
            break
        payload = r.json()
        chunk = payload.get("data") if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
        if not chunk:
            break
        products.extend(chunk)
        if len(chunk) < 10:
            break

    # Fallback: query mapped product IDs directly from data/printify_sku_map.json if list endpoint returned 0
    if not products and os.path.exists(MAP_FP):
        smap = json.load(open(MAP_FP, encoding="utf-8-sig"))
        for sku_key, info in (smap.items() if isinstance(smap, dict) else []):
            pid = info.get("product_id") if isinstance(info, dict) else None
            if not pid:
                continue
            pr = requests.get(f"https://api.printify.com/v1/shops/{shop_id}/products/{pid}.json", headers=hdrs, timeout=20)
            if pr.status_code == 200:
                products.append(pr.json())
            else:
                print(f"  [WARN] Direct lookup {sku_key} ({pid}) -> HTTP {pr.status_code}")

    if not products:
        print("  [WARN] No products returned from Printify API for Shop", shop_id)
        if os.path.exists(MAP_FP):
            print("  [LOCAL MAP]", open(MAP_FP, encoding="utf-8-sig").read()[:400])
        return

    mismatches = 0
    matched = 0
    updated_prods = 0

    for p in products:
        pid = p.get("id")
        title = str(p.get("title") or "")
        # Identify CDX-001..CDX-006 parent SKU
        parent_sku = ""
        for i in range(1, 7):
            tag = f"CDX-00{i}"
            if tag in title.upper() or f"00{i}" in title:
                parent_sku = tag
                break
        if not parent_sku:
            continue

        enabled = [v for v in (p.get("variants") or []) if v.get("is_enabled")]
        prod_needs_update = False
        print(f"\n  [{parent_sku}] Printify ID={pid} | EnabledVariants={len(enabled)} | {title[:44]}")
        new_variants_payload = []

        for v in (p.get("variants") or []):
            v_copy = {"id": v["id"], "price": v["price"], "is_enabled": bool(v.get("is_enabled"))}
            if v.get("is_enabled"):
                sz = parse_size_from_title(v.get("title", ""))
                expected = f"{parent_sku}-{sz}" if sz else f"{parent_sku}-{v['id']}"
                actual = str(v.get("sku") or "").strip()
                if actual == expected:
                    matched += 1
                    print(f"    [MATCH]    Size={sz:<3} | Printify='{actual}' == TikTok='{expected}'")
                else:
                    mismatches += 1
                    prod_needs_update = True
                    print(f"    [MISMATCH] Size={sz:<3} | Printify='{actual}' != TikTok='{expected}'")
                if apply_fix and actual != expected:
                    v_copy["sku"] = expected
                elif actual:
                    v_copy["sku"] = actual
            new_variants_payload.append(v_copy)

        if apply_fix and prod_needs_update:
            ur = requests.put(
                f"https://api.printify.com/v1/shops/{shop_id}/products/{pid}.json",
                headers={**hdrs, "Content-Type": "application/json"},
                json={"variants": new_variants_payload},
                timeout=20,
            )
            if ur.status_code == 200:
                updated_prods += 1
                print(f"    [UPDATED] Synced Printify custom SKUs for {parent_sku} -> CDX-00X-S..2XL")
            else:
                print(f"    [ERR PUT] HTTP {ur.status_code}: {ur.text[:140]}")

    print("\n" + "-" * 74)
    print(f" SUMMARY: Matched={matched} | Mismatches={mismatches} | PrintifyProductsUpdated={updated_prods}")
    if mismatches > 0 and not apply_fix:
        print(" TIP: Run 'python modules\\check_printify_vs_tiktok_skus.py --apply-skus' to align Printify SKUs to CDX-001-S..CDX-006-2XL.")
    print("=" * 74)


if __name__ == "__main__":
    main()
