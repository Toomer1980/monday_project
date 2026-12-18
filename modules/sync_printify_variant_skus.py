import json
import os
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
MAP_FP = os.path.join(ROOT, "data", "printify_sku_map.json")
OUT_FP = os.path.join(ROOT, "data", "printify_variant_skus_aligned.json")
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


def detect_size(v):
    title = str((v or {}).get("title") or "").upper()
    opts = [str(o).upper() for o in ((v or {}).get("options") or [])]
    tokens = title.replace("/", " ").replace("|", " ").replace("-", " ").split() + opts
    for sz in ("2XL", "XL", "S", "M", "L"):
        if sz in tokens or title.endswith(" " + sz):
            return sz
    return ""


def fetch_products(shop_id, hdrs):
    prods = []
    for page in range(1, 10):
        r = requests.get(
            f"https://api.printify.com/v1/shops/{shop_id}/products.json",
            params={"limit": 10, "page": page},
            headers=hdrs,
            timeout=20,
        )
        if r.status_code != 200:
            break
        data = r.json()
        chunk = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        if not chunk:
            break
        prods.extend(chunk)
        if len(chunk) < 10:
            break

    if not prods and os.path.exists(MAP_FP):
        smap = json.load(open(MAP_FP, encoding="utf-8-sig"))
        for _, info in (smap.items() if isinstance(smap, dict) else []):
            pid = info.get("product_id") if isinstance(info, dict) else None
            if not pid:
                continue
            pr = requests.get(f"https://api.printify.com/v1/shops/{shop_id}/products/{pid}.json", headers=hdrs, timeout=20)
            if pr.status_code == 200:
                prods.append(pr.json())
    return prods


def main():
    dry_run = "--dry-run" in sys.argv
    print("=" * 74)
    print(" ALIGNING PRINTIFY SHOP 30053223 VARIANT SKUs -> CDX-001-S..CDX-006-2XL")
    print("=" * 74)

    tok = load_env("PRINTIFY_API_TOKEN")
    shop_id = load_env("PRINTIFY_SHOP_ID") or "30053223"
    if not tok:
        print("  [ABORT] PRINTIFY_API_TOKEN not set in .env")
        return

    hdrs = {"Authorization": f"Bearer {tok}", "User-Agent": "OracleSystems-SovereignCore/1.0"}
    prods = fetch_products(shop_id, hdrs)
    if not prods:
        print(f"  [WARN] Could not retrieve product list for Printify Shop {shop_id}.")
        return

    aligned_map = {}
    updated_count = 0
    matched_count = 0

    for p in prods:
        pid = p.get("id")
        title = str(p.get("title") or "")
        parent_sku = ""
        for i in range(1, 7):
            tag = f"CDX-00{i}"
            if tag in title.upper() or f"00{i}" in title:
                parent_sku = tag
                break
        if not parent_sku:
            continue

        variants = p.get("variants") or []
        put_variants = []
        changed = False
        sku_pairs = {}

        for v in variants:
            v_item = {"id": v["id"], "price": v["price"], "is_enabled": bool(v.get("is_enabled"))}
            cur_sku = str(v.get("sku") or "").strip()
            if v.get("is_enabled"):
                sz = detect_size(v)
                target_sku = f"{parent_sku}-{sz}" if sz else f"{parent_sku}-{v['id']}"
                if cur_sku == target_sku:
                    matched_count += 1
                    v_item["sku"] = cur_sku
                else:
                    changed = True
                    v_item["sku"] = target_sku
                sku_pairs[target_sku] = {"variant_id": v["id"], "title": v.get("title", ""), "price_cents": v["price"]}
            elif cur_sku:
                v_item["sku"] = cur_sku
            put_variants.append(v_item)

        aligned_map[parent_sku] = {"printify_product_id": pid, "variants": sku_pairs}
        if changed and not dry_run:
            ur = requests.put(
                f"https://api.printify.com/v1/shops/{shop_id}/products/{pid}.json",
                headers={**hdrs, "Content-Type": "application/json"},
                json={"variants": put_variants},
                timeout=20,
            )
            if ur.status_code == 200:
                updated_count += 1
                print(f"  [ALIGNED] {parent_sku} ({pid}) -> {list(sku_pairs.keys())}")
            else:
                print(f"  [ERR PUT] {parent_sku} HTTP {ur.status_code}: {ur.text[:140]}")
        else:
            print(f"  [VERIFIED] {parent_sku} ({pid}) -> {list(sku_pairs.keys())}")

    os.makedirs(os.path.dirname(OUT_FP), exist_ok=True)
    with open(OUT_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(aligned_map, f, indent=2)

    print("-" * 74)
    print(f" [DONE] Products={len(aligned_map)} | AlreadyMatched={matched_count} | NewlyAligned={updated_count} | Map={OUT_FP}")
    print("=" * 74)


if __name__ == "__main__":
    main()
