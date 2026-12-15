import os
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

LOG_FP = os.path.join(ROOT, "logs", "port8010_startup.log")
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
os.makedirs(os.path.dirname(LOG_FP), exist_ok=True)
D = chr(36)

print("=" * 74)
print(" STARTING LOCAL PORT 8010 & VERIFYING LIVE $5.79 CODEX SHIPPING")
print("=" * 74)

# Stop any stale hub processes
kill_ps = (
    f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
    f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py|run_local_8010\\.py' }} | "
    f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue }}"
)
subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
time.sleep(1)

# Create explicit waitress/flask launcher so Port 8010 always binds even if __main__ changed
launcher_fp = os.path.join(ROOT, "modules", "run_local_8010.py")
launcher_code = (
    "import os, sys\n"
    "ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
    "if ROOT not in sys.path:\n"
    "    sys.path.insert(0, ROOT)\n"
    "from modules import revenue_streams_hub as hub\n"
    "hub.app.run(host='127.0.0.1', port=8010, debug=False, use_reloader=False, threaded=True)\n"
)
with open(launcher_fp, "w", encoding="utf-8", newline="\n") as f:
    f.write(launcher_code)

# Launch detached with stdout/stderr captured to logs/port8010_startup.log
log_fh = open(LOG_FP, "w", encoding="utf-8", errors="replace")
flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
proc = subprocess.Popen([sys.executable, launcher_fp], cwd=ROOT, stdout=log_fh, stderr=subprocess.STDOUT, creationflags=flags)

local_ok = False
for _ in range(15):
    time.sleep(1)
    if proc.poll() is not None:
        break
    try:
        r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=3)
        if r.status_code == 200:
            j = r.json()
            cat = requests.get("http://127.0.0.1:8010/catalog", timeout=5).text
            svg4 = requests.get("http://127.0.0.1:8010/api/sku-art/CDX-004.svg", timeout=5).text
            print(f"  [PASS] Local Port 8010 Online | PID={proc.pid} | Stripe={j.get('stripe_key_mode')} | SKUs={j.get('streams_count')} | 4KHero={'SOVEREIGN_VISUAL_UPGRADE_V2' in cat} | CDX-004_$34={'$34' in svg4}")
            local_ok = True
            break
    except Exception:
        pass

if not local_ok:
    log_fh.flush()
    err_tail = open(LOG_FP, encoding="utf-8", errors="replace").read().strip()[-600:]
    print(f"  [FAIL] Port 8010 failed to bind (rc={proc.poll()}). Startup log:\n{err_tail}")

# Independent checkout check for BOTH Local 8010 and Render (auto-expires test sessions)
from modules.stripe_key_resolver import resolve_stripe_live_key
sk, _ = resolve_stripe_live_key()


def verify_checkout(label, base_url):
    try:
        cr = requests.post(f"{base_url}/api/streams/checkout", json={"sku": "CDX-001", "email": "ttoomer1027@gmail.com"}, timeout=25)
        if cr.status_code != 200:
            print(f"  [FAIL] {label} checkout HTTP {cr.status_code}: {cr.text[:140]}")
            return
        cj = cr.json()
        sid = cj.get("session_id") or ""
        if not sid and cj.get("checkout_url"):
            for part in str(cj["checkout_url"]).split("/"):
                if part.startswith("cs_"):
                    sid = part.split("#")[0].split("?")[0]
                    break
        if not sid or not sk:
            print(f"  [WARN] {label} created checkout but session_id/Stripe key unavailable.")
            return
        sr = requests.get(f"https://api.stripe.com/v1/checkout/sessions/{sid}", auth=(sk, ""), timeout=15).json()
        ship_opts = sr.get("shipping_options") or []
        ship_amt = int((ship_opts[0].get("shipping_amount") if ship_opts else 0) or 0)
        sub_amt = int(sr.get("amount_subtotal") or 0)
        tot_amt = int(sr.get("amount_total") or 0)
        requests.post(f"https://api.stripe.com/v1/checkout/sessions/{sid}/expire", auth=(sk, ""), timeout=15)
        tag = "PASS" if (ship_amt == 579 and sub_amt == 2800 and tot_amt == 3379) else "FAIL"
        print(f"  [{tag}] {label} CDX-001 | Subtotal=${sub_amt/100:.2f} | Shipping=${ship_amt/100:.2f} | Total=${tot_amt/100:.2f} (auto-expired)")
    except Exception as ex:
        print(f"  [FAIL] {label} checkout check error: {str(ex)[:140]}")


if local_ok:
    verify_checkout("Local 8010 ", "http://127.0.0.1:8010")
verify_checkout("Live Render", "https://sovereigncore-gateway.onrender.com")
print("=" * 74)
