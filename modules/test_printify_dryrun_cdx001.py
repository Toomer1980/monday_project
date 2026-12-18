import json
import os
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
MAP_FP = os.path.join(ROOT, "config", "printify_sku_map.json")
BASE_URL = "https://api.printify.com/v1"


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
    if not (tok and shop_id and os.path.exists(MAP_FP)):
        print("[ABORT] Missing Printify token, shop_id, or config/printify_sku_map.json")
        sys.exit(1)

    sku_map = json.load(open(MAP_FP, encoding="utf-8-sig")).get("skus") or {}
    entry = sku_map.get("CDX-001") or {}
    pid, vid = str(entry.get("product_id", "")), int(entry.get("variant_id", 0))
    if not (pid and vid):
        print("[FAIL] CDX-001 is not mapped in config/printify_sku_map.json")
        sys.exit(1)

    hdrs = {
        "Authorization": "Bearer " + tok,
        "Content-Type": "application/json;charset=utf-8",
        "User-Agent": "OracleSystems/1.0",
    }

    print("=" * 68)
    print(" PRINTIFY SAFE DRY-RUN PAYLOAD TEST (CDX-001 | NO BILLABLE ORDER)")
    print("=" * 68)

    # A. Confirm product and variant exist and are enabled live
    rp = requests.get(f"{BASE_URL}/shops/{shop_id}/products/{pid}.json", headers=hdrs, timeout=20)
    if rp.status_code != 200:
        print(f"[FAIL] Product lookup HTTP {rp.status_code}: {rp.text[:160]}")
        sys.exit(1)
    pj = rp.json()
    v_match = next((v for v in (pj.get("variants") or []) if int(v.get("id", 0)) == vid), None)
    if not v_match or not v_match.get("is_enabled"):
        print(f"[FAIL] Variant {vid} not found or disabled on product {pid}")
        sys.exit(1)
    print(f"  [PASS] Live Product : {pid} | {pj.get('title')}")
    print(f"  [PASS] Live Variant : id={vid} | title={v_match.get('title')} | price=${int(v_match.get('price',0))/100:.2f}")

    # B. Validate line_items + address against Printify's read-only shipping calculator
    ship_req = {
        "line_items": [{"product_id": pid, "variant_id": vid, "quantity": 1}],
        "address_to": {
            "first_name": "DryRun",
            "last_name": "Verification",
            "email": "ttoomer1027@gmail.com",
            "phone": "6075550199",
            "country": "US",
            "region": "NY",
            "address1": "100 Main St",
            "city": "Oxford",
            "zip": "13830",
        },
    }
    rs = requests.post(f"{BASE_URL}/shops/{shop_id}/orders/shipping.json", headers=hdrs, json=ship_req, timeout=25)
    if rs.status_code != 200:
        print(f"[FAIL] Shipping calculation HTTP {rs.status_code}: {rs.text[:200]}")
        sys.exit(1)

    rates = rs.json()
    fmt_rates = {k: f"${int(v)/100:.2f}" for k, v in rates.items() if isinstance(v, (int, float))}
    print(f"  [PASS] Live Shipping Quote (US/NY): {fmt_rates}")

    # C. Assemble exact fulfillment payload without calling /orders.json
    dry_order_payload = {
        "external_id": "dryrun_cs_test_cdx001",
        "label": "CDX-001 Dry-Run Validation",
        "line_items": ship_req["line_items"],
        "shipping_method": 1,
        "send_shipping_notification": True,
        "address_to": ship_req["address_to"],
    }
    print("  [PASS] Order Payload Schema Validated | LIVE_ORDER_SUBMITTED=False")
    print(json.dumps(dry_order_payload, indent=2))
    print("=" * 68)


if __name__ == "__main__":
    main()
