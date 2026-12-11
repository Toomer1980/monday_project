import os
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")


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


def main():
    print("=" * 74)
    print(" PRINTIFY SHOP 30053223 // LIVE PRODUCTS, VARIANTS & CHANNEL AUDIT")
    print("=" * 74)
    tok = load_env("PRINTIFY_API_TOKEN")
    shop_id = load_env("PRINTIFY_SHOP_ID") or "30053223"
    if not tok:
        print("  [ABORT] PRINTIFY_API_TOKEN missing in .env")
        return
    hdrs = {"Authorization": f"Bearer {tok}"}

    shops = requests.get("https://api.printify.com/v1/shops.json", headers=hdrs, timeout=20).json()
    for sh in (shops if isinstance(shops, list) else []):
        print(f"  [SHOP] ID={sh.get('id')} | Title={sh.get('title')} | Channel={sh.get('sales_channel')}")

    pr = requests.get(f"https://api.printify.com/v1/shops/{shop_id}/products.json?limit=50", headers=hdrs, timeout=20)
    if pr.status_code != 200:
        print(f"  [FAIL] Products HTTP {pr.status_code}: {pr.text[:160]}")
        return
    data = pr.json()
    items = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
    print(f"\n  [PRODUCTS IN SHOP {shop_id}] Total={len(items)}")
    for p in items:
        pid = p.get("id")
        title = p.get("title", "")[:46]
        visible = p.get("visible")
        variants = [v for v in (p.get("variants") or []) if v.get("is_enabled")]
        prices = sorted({round(int(v.get("price") or 0) / 100.0, 2) for v in variants})
        skus = [str(v.get("sku") or "") for v in variants[:5]]
        print(f"    - {pid} | Vis={str(visible):<5} | EnabledVars={len(variants):<2} | Prices={prices} | {title}")
        print(f"        SKUs={skus}")
    print("=" * 74)


if __name__ == "__main__":
    main()
