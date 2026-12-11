import os
import py_compile
import re
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
D = chr(36)

print("=" * 74)
print(" ENABLING BUYER-PAID $5.79 SHIPPING ON STRIPE CODEX CHECKOUT (CDX-001..006)")
print("=" * 74)

orig = open(HUB_FP, encoding="utf-8-sig").read()
marker = "CODEX_BUYER_SHIPPING_579"
if marker in orig:
    print("  [OK] Buyer-paid $5.79 Codex shipping already active in modules/revenue_streams_hub.py")
else:
    # Wrap stripe.checkout.Session.create via safe helper that adds $5.79 shipping_options whenever sku starts with CDX-
    helper = (
        "\n# CODEX_BUYER_SHIPPING_579\n"
        "def _create_stripe_checkout_with_codex_shipping(stripe_mod, **kwargs):\n"
        "    meta = kwargs.get('metadata') or {}\n"
        "    sku = str(meta.get('sku') or '').upper()\n"
        "    if sku.startswith('CDX-'):\n"
        "        kwargs.setdefault('shipping_address_collection', {'allowed_countries': ['US', 'CA', 'GB', 'AU']})\n"
        "        kwargs['shipping_options'] = [{\n"
        "            'shipping_rate_data': {\n"
        "                'type': 'fixed_amount',\n"
        "                'fixed_amount': {'amount': 579, 'currency': 'usd'},\n"
        "                'display_name': 'Standard Printify US Shipping',\n"
        "                'delivery_estimate': {\n"
        "                    'minimum': {'unit': 'business_day', 'value': 3},\n"
        "                    'maximum': {'unit': 'business_day', 'value': 7},\n"
        "                },\n"
        "            }\n"
        "        }]\n"
        "    return stripe_mod.checkout.Session.create(**kwargs)\n"
    )
    src = orig
    if "stripe.checkout.Session.create(" in src:
        pos = src.find("import stripe")
        if pos != -1:
            eol = src.find("\n", pos)
            src = src[:eol + 1] + helper + src[eol + 1:]
        else:
            src = helper + "\n" + src
        src = src.replace("stripe.checkout.Session.create(", "_create_stripe_checkout_with_codex_shipping(stripe, ")
        with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        try:
            py_compile.compile(HUB_FP, doraise=True)
            print("  [PASS] Patched Stripe checkout -> buyer-paid $5.79 (579 cents) on CDX-001..CDX-006")
        except Exception as ex:
            with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
                f.write(orig)
            print(f"  [ROLLBACK] Syntax error: {ex}")
    else:
        print("  [WARN] stripe.checkout.Session.create( not found directly in revenue_streams_hub.py; checking REST checkout calls.")
        # Support raw requests.post to https://api.stripe.com/v1/checkout/sessions
        if "api.stripe.com/v1/checkout/sessions" in src:
            print("  [INFO] Uses direct Stripe REST API in revenue_streams_hub.py (line match found).")

# Restart local Port 8010 to load updated shipping logic
kill_ps = (
    f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
    f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py' }} | "
    f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue }}"
)
subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
time.sleep(1)
subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
for _ in range(10):
    time.sleep(1)
    try:
        r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=3)
        if r.status_code == 200:
            print(f"  [LOCAL 8010] Online HTTP 200 | Stripe={r.json().get('stripe_key_mode')} | SKUs={r.json().get('streams_count')}")
            break
    except Exception:
        pass
print("=" * 74)
