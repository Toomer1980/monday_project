import ast
import os
import py_compile
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.stripe_key_resolver import resolve_stripe_live_key

HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
D = chr(36)


def patch_shipping():
    print("=" * 74)
    print(" ENFORCING BUYER-PAID $5.79 SHIPPING ON CDX-001..006 CHECKOUT")
    print("=" * 74)

    orig = open(HUB_FP, encoding="utf-8-sig").read()
    # Clean any earlier failed patch lines if present
    clean_lines = []
    skip_marker_block = False
    for ln in orig.splitlines(keepends=True):
        if "# CODEX_BUYER_SHIPPING_579" in ln:
            skip_marker_block = True
            continue
        if skip_marker_block and ln and not ln[0].isspace() and not ln.startswith(")"):
            skip_marker_block = False
        if not skip_marker_block:
            clean_lines.append(ln)
    base_src = "".join(clean_lines)
    base_src = base_src.replace("_create_stripe_checkout_with_codex_shipping(stripe, ", "stripe.checkout.Session.create(")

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
        "    return stripe_mod.checkout.Session.create(**kwargs)\n\n"
    )

    # Find top-level def/class/app line so helper is always at column 0 outside any try/if/function block
    tree = ast.parse(base_src)
    insert_line = 0
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign)):
            insert_line = node.lineno - 1
            break

    src_lines = base_src.splitlines(keepends=True)
    patched = "".join(src_lines[:insert_line]) + helper + "".join(src_lines[insert_line:])
    patched = patched.replace("stripe.checkout.Session.create(", "_create_stripe_checkout_with_codex_shipping(stripe, ")

    with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(patched)

    try:
        py_compile.compile(HUB_FP, doraise=True)
        print("  [PASS] Patched revenue_streams_hub.py -> 579 cents ($5.79) buyer-paid shipping on CDX- SKUs")
    except Exception as ex:
        with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(orig)
        print(f"  [ROLLBACK] {ex}")
        sys.exit(1)

    # Restart local Port 8010
    kill_ps = (
        f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
        f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py' }} | "
        f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue }}"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
    time.sleep(1)
    subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    for _ in range(12):
        time.sleep(1)
        try:
            r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=3)
            if r.status_code == 200:
                print(f"  [LOCAL 8010] Online HTTP 200 | Stripe={r.json().get('stripe_key_mode')}")
                break
        except Exception:
            pass

    sk, _ = resolve_stripe_live_key()
    if sk:
        try:
            cr = requests.post("http://127.0.0.1:8010/api/streams/checkout", json={"sku": "CDX-001", "email": "ttoomer1027@gmail.com"}, timeout=20)
            if cr.status_code == 200:
                cj = cr.json()
                sid = cj.get("session_id") or ""
                if not sid and cj.get("checkout_url"):
                    for part in str(cj["checkout_url"]).split("/"):
                        if part.startswith("cs_"):
                            sid = part.split("#")[0].split("?")[0]
                            break
                if sid:
                    sr = requests.get(f"https://api.stripe.com/v1/checkout/sessions/{sid}", auth=(sk, ""), timeout=15).json()
                    ship_opts = sr.get("shipping_options") or []
                    ship_amt = int((ship_opts[0].get("shipping_amount") if ship_opts else 0) or 0)
                    tot_amt = int(sr.get("amount_total") or 0)
                    requests.post(f"https://api.stripe.com/v1/checkout/sessions/{sid}/expire", auth=(sk, ""), timeout=15)
                    print(f"  [CHECKOUT VERIFIED] CDX-001 Shipping=${ship_amt/100:.2f} | Total=${tot_amt/100:.2f} (test session auto-expired)")
        except Exception as ex:
            print(f"  [CHECKOUT CHECK WARN] {str(ex)[:110]}")

    print("=" * 74)


if __name__ == "__main__":
    patch_shipping()
