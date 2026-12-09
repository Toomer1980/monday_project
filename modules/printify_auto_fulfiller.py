import json
import os
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
QUEUE_DIR = os.path.join(ROOT, "deliverables", "printify_queue")
STATE_FP = os.path.join(ROOT, "data", "printify_orders_log.json")
ORDERS_FP = os.path.join(ROOT, "data", "fulfilled_stripe_orders.json")


def load_env_key(name: str) -> str:
    v = os.environ.get(name, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == name:
                    return val.strip().strip('"').strip("'")
    return ""


def is_physical_merch(sku: str) -> bool:
    s = (sku or "").upper()
    return s.startswith("CDX-") or any(k in s for k in ("MUG", "TEE", "HOODIE", "DECK", "MAT", "MERCH", "COLLECTOR", "BUNDLE"))


def fulfill_printify_order(session_id: str, sku: str, buyer_email: str, shipping: dict = None) -> dict:
    os.makedirs(QUEUE_DIR, exist_ok=True)
    token = load_env_key("PRINTIFY_API_TOKEN")
    shop_id = load_env_key("PRINTIFY_SHOP_ID")
    log = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    if session_id in log:
        return log[session_id]

    addr = shipping or {}
    # PRINTIFY_SKU_MAP_HOOK
    _map_fp = os.path.join(ROOT, "config", "printify_sku_map.json")
    _li = {"sku": sku, "quantity": 1}
    if os.path.exists(_map_fp):
        _m = (json.load(open(_map_fp, encoding="utf-8-sig")).get("skus") or {}).get(sku.upper()) or {}
        if _m.get("product_id") and _m.get("variant_id"):
            _li = {"product_id": str(_m["product_id"]), "variant_id": int(_m["variant_id"]), "quantity": 1}
    payload = {
        "external_id": session_id,
        "label": f"Oracle-{sku}",
        "line_items": [_li],
        "shipping_method": 1,
        "send_shipping_notification": True,
        "address_to": {
            "first_name": addr.get("name", "Oracle Collector").split()[0],
            "last_name": " ".join(addr.get("name", "Customer").split()[1:]) or "Customer",
            "email": buyer_email,
            "country": addr.get("country", "US"),
            "region": addr.get("state", ""),
            "address1": addr.get("line1", "PENDING_BUYER_CONFIRMATION"),
            "city": addr.get("city", ""),
            "zip": addr.get("postal_code", ""),
        },
    }

    status = "QUEUED_AWAITING_PRINTIFY_KEY"
    api_resp = {}
    if token and shop_id and addr.get("line1"):
        try:
            r = requests.post(
                f"https://api.printify.com/v1/shops/{shop_id}/orders.json",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json=payload, timeout=20,
            )
            status = "SUBMITTED_LIVE" if r.status_code in (200, 201) else f"API_HTTP_{r.status_code}"
            api_resp = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"text": r.text[:160]}
        except Exception as ex:
            status = f"ERR:{type(ex).__name__}"

    q_fp = os.path.join(QUEUE_DIR, f"printify_{sku}_{session_id[:14]}.json")
    json.dump({"status": status, "payload": payload, "api_resp": api_resp, "ts_utc": datetime.now(timezone.utc).isoformat()},
              open(q_fp, "w", encoding="utf-8", newline="\n"), indent=2)
    rec = {"status": status, "sku": sku, "file": q_fp, "ts_utc": datetime.now(timezone.utc).isoformat()}
    log[session_id] = rec
    json.dump(log, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    return rec


def main():
    has_key = bool(load_env_key("PRINTIFY_API_TOKEN") and load_env_key("PRINTIFY_SHOP_ID"))
    orders = json.load(open(ORDERS_FP, encoding="utf-8-sig")) if os.path.exists(ORDERS_FP) else {}
    processed = 0
    for sid, info in orders.items():
        if is_physical_merch(info.get("sku", "")):
            fulfill_printify_order(sid, info.get("sku", ""), info.get("buyer_email", ""))
            processed += 1
    print(f"[PRINTIFY BRIDGE] API_Configured={has_key} | PhysicalOrdersChecked={processed} | QueueDir={QUEUE_DIR}")


if __name__ == "__main__":
    main()