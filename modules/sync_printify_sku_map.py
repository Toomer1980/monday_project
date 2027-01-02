import json
import os
import py_compile
import re
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
MAP_FP = os.path.join(ROOT, "config", "printify_sku_map.json")
FUL_FP = os.path.join(ROOT, "modules", "printify_auto_fulfiller.py")
CODEX_SKUS = ["CDX-001", "CDX-002", "CDX-003", "CDX-004", "CDX-005", "CDX-006"]


def load_env():
    env = {}
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main():
    env = load_env()
    tok = env.get("PRINTIFY_API_TOKEN", "")
    shop_id = env.get("PRINTIFY_SHOP_ID", "")
    if not (tok and shop_id):
        print("[SKIP] Printify token or shop_id missing from .env")
        return

    r = requests.get(
        f"https://api.printify.com/v1/shops/{shop_id}/products.json",
        headers={"Authorization": "Bearer " + tok, "User-Agent": "OracleSystems/1.0"},
        timeout=20,
    )
    if r.status_code != 200:
        print(f"[FAIL] Printify products HTTP {r.status_code}: {r.text[:160]}")
        return

    raw = r.json()
    products = raw.get("data", []) if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
    existing = json.load(open(MAP_FP, encoding="utf-8-sig")) if os.path.exists(MAP_FP) else {}
    sku_map = existing.get("skus", {}) if isinstance(existing, dict) else {}

    print("=" * 68)
    print(f" PRINTIFY SHOP {shop_id} PRODUCTS & SKU MAP")
    print("=" * 68)
    print(f"  Live Printify Products Found: {len(products)}")

    catalog_index = []
    for p in products:
        pid = str(p.get("id", ""))
        title = p.get("title", "Untitled")
        enabled = [v for v in (p.get("variants") or []) if v.get("is_enabled")]
        first_v = enabled[0] if enabled else ((p.get("variants") or [{}])[0])
        vid = first_v.get("id")
        vsku = str(first_v.get("sku") or "").strip()
        catalog_index.append({"product_id": pid, "title": title, "default_variant_id": vid, "default_sku": vsku, "enabled_variants": len(enabled)})
        print(f"  - [{pid}] {title[:42]} | default_variant={vid} | enabled={len(enabled)} | sku={vsku}")

        m = re.search(r"(CDX-00[1-6])", (title + " " + vsku).upper())
        if m and pid and vid:
            sku_map[m.group(1)] = {"product_id": pid, "variant_id": int(vid), "title": title}
        for v in enabled:
            vs = str(v.get("sku") or "").strip().upper()
            if vs.startswith("CDX-") or vs.startswith("ORACLE-"):
                sku_map[vs] = {"product_id": pid, "variant_id": int(v["id"]), "title": f"{title} ({v.get('title','')})"}

    for sku in CODEX_SKUS:
        sku_map.setdefault(sku, {"product_id": "", "variant_id": 0, "title": f"UNMAPPED - Create {sku} in Printify then re-run sync"})

    os.makedirs(os.path.dirname(MAP_FP), exist_ok=True)
    with open(MAP_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"shop_id": shop_id, "skus": sku_map, "shop_products": catalog_index}, f, indent=2)

    mapped_cnt = sum(1 for v in sku_map.values() if v.get("product_id") and v.get("variant_id"))
    print(f"  [MAP SAVED] {MAP_FP} | Mapped={mapped_cnt}/{len(sku_map)}")
    if len(products) == 0:
        print("  [NEXT] Create your CDX-001..CDX-006 products in Printify (put 'CDX-001' etc. in the title or SKU),")
        print("         then re-run: python modules\\sync_printify_sku_map.py")

    # Upgrade printify_auto_fulfiller.py to use config/printify_sku_map.json
    if os.path.exists(FUL_FP):
        src = open(FUL_FP, encoding="utf-8-sig").read()
        if "PRINTIFY_SKU_MAP_HOOK" not in src and '"line_items": [{"sku": sku, "quantity": 1}],' in src:
            hook = (
                '    # PRINTIFY_SKU_MAP_HOOK\n'
                '    _map_fp = os.path.join(ROOT, "config", "printify_sku_map.json")\n'
                '    _li = {"sku": sku, "quantity": 1}\n'
                '    if os.path.exists(_map_fp):\n'
                '        _m = (json.load(open(_map_fp, encoding="utf-8-sig")).get("skus") or {}).get(sku.upper()) or {}\n'
                '        if _m.get("product_id") and _m.get("variant_id"):\n'
                '            _li = {"product_id": str(_m["product_id"]), "variant_id": int(_m["variant_id"]), "quantity": 1}\n'
                '    payload = {'
            )
            src = src.replace("    payload = {", hook, 1)
            src = src.replace('"line_items": [{"sku": sku, "quantity": 1}],', '"line_items": [_li],', 1)
            with open(FUL_FP, "w", encoding="utf-8", newline="\n") as f:
                f.write(src)
            py_compile.compile(FUL_FP, doraise=True)
            print("  [OK] Upgraded printify_auto_fulfiller.py to submit mapped product_id + variant_id")
    print("=" * 68)


if __name__ == "__main__":
    main()
