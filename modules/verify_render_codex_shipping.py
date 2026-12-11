import os
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.stripe_key_resolver import resolve_stripe_live_key

BASE = "https://sovereigncore-gateway.onrender.com"


def inspect_checkout(base_url, sk):
    r = requests.post(
        f"{base_url}/api/streams/checkout",
        json={"sku": "CDX-001", "email": "ttoomer1027@gmail.com"},
        timeout=30,
    )
    if r.status_code != 200:
        return False, f"Checkout HTTP {r.status_code}: {r.text[:140]}"
    j = r.json()
    sid = j.get("session_id") or j.get("id") or ""
    if not sid and j.get("checkout_url"):
        # Extract cs_live_... from URL if needed
        for part in str(j["checkout_url"]).split("/"):
            if part.startswith("cs_"):
                sid = part.split("#")[0].split("?")[0]
                break
    if not sid:
        return False, f"No session_id in response: {str(j)[:140]}"

    sr = requests.get(f"https://api.stripe.com/v1/checkout/sessions/{sid}", auth=(sk, ""), timeout=20)
    if sr.status_code != 200:
        return False, f"Stripe inspect HTTP {sr.status_code}"
    sess = sr.json()
    ship_opts = sess.get("shipping_options") or []
    ship_amt = int((ship_opts[0].get("shipping_amount") if ship_opts else 0) or 0)
    sub_amt = int(sess.get("amount_subtotal") or 0)
    tot_amt = int(sess.get("amount_total") or 0)

    # Immediately expire the test session so Stripe stays 100% clean
    requests.post(f"https://api.stripe.com/v1/checkout/sessions/{sid}/expire", auth=(sk, ""), timeout=15)

    ok = (ship_amt == 579 and sub_amt == 2800 and tot_amt == 3379)
    return ok, f"Session={sid[:18]}... (auto-expired) | Subtotal=${sub_amt/100:.2f} | Shipping=${ship_amt/100:.2f} | Total=${tot_amt/100:.2f}"


def main():
    sk, _ = resolve_stripe_live_key()
    print("=" * 74)
    print(" LIVE RENDER VERIFICATION: CDX-001 $5.79 SHIPPING & CDX-004 $34 BADGE")
    print("=" * 74)

    # Wait up to 150s for Render to finish auto-deploying the push
    svg_ok = False
    for attempt in range(1, 7):
        try:
            svg4 = requests.get(f"{BASE}/api/sku-art/CDX-004.svg", timeout=25).text
            cat_html = requests.get(f"{BASE}/catalog", timeout=25).text
            svg_ok = ("$34" in svg4)
            v2_ok = ("SOVEREIGN_VISUAL_UPGRADE_V2" in cat_html)
            print(f"  [RENDER CHECK {attempt}/6] CDX-004_Shows_$34={svg_ok} | Upgraded4KHero={v2_ok}")
            if svg_ok and v2_ok:
                break
        except Exception as ex:
            print(f"  [RENDER CHECK {attempt}/6] Waiting for deploy: {str(ex)[:90]}")
        time.sleep(25)

    if not sk:
        print("  [WARN] Stripe live key not found locally; cannot inspect session shipping_amount.")
        return

    ok_loc, msg_loc = inspect_checkout("http://127.0.0.1:8010", sk)
    print(f"  [{'PASS' if ok_loc else 'FAIL'}] Local 8010 CDX-001  : {msg_loc}")

    ok_ren, msg_ren = inspect_checkout(BASE, sk)
    if not ok_ren:
        print("  [WAIT] Render may still be finishing build; retrying in 45s...")
        time.sleep(45)
        ok_ren, msg_ren = inspect_checkout(BASE, sk)
    print(f"  [{'PASS' if ok_ren else 'FAIL'}] Live Render CDX-001 : {msg_ren}")
    print("=" * 74)


if __name__ == "__main__":
    main()
