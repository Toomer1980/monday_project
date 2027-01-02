import os
import subprocess
import sys
import time
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FP = os.path.join(ROOT, "logs", "onboot_verify.log")
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable

os.makedirs(os.path.dirname(LOG_FP), exist_ok=True)


def log(msg):
    line = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}] {msg}"
    print(line)
    with open(LOG_FP, "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def port8010_ok():
    try:
        r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=3)
        return r.status_code == 200, r.json() if r.status_code == 200 else {}
    except Exception:
        return False, {}


def main():
    # Optional chained original bootstrap script passed as --chain <path>
    if "--chain" in sys.argv:
        idx = sys.argv.index("--chain")
        if idx + 1 < len(sys.argv):
            orig = sys.argv[idx + 1]
            if os.path.exists(orig) and os.path.abspath(orig) != os.path.abspath(__file__):
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                subprocess.Popen([PYW, orig], cwd=ROOT, creationflags=flags)
                log(f"Chained original bootstrap target -> {orig}")

    ok, data = port8010_ok()
    if ok:
        log(f"[PASS] Port 8010 already healthy | Streams={data.get('streams_count')} | Stripe={data.get('stripe_key_mode')}")
        return

    if not os.path.exists(HUB_FP):
        log(f"[FAIL] Missing hub script: {HUB_FP}")
        sys.exit(1)

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=flags)
    log(f"Started revenue_streams_hub.py via {PYW}")

    for _ in range(15):
        time.sleep(1)
        ok, data = port8010_ok()
        if ok:
            log(f"[PASS] Port 8010 online after startup | Streams={data.get('streams_count')} | Stripe={data.get('stripe_key_mode')}")
            return

    log("[FAIL] Port 8010 did not respond within 15s after startup attempt.")
    sys.exit(1)


if __name__ == "__main__":
    main()
