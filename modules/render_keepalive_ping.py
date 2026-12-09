import os
import sys
import time
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FP = os.path.join(ROOT, "logs", "render_keepalive.log")
URL = "https://sovereigncore-gateway.onrender.com/api/streams/status"
MAX_LINES = 500

os.makedirs(os.path.dirname(LOG_FP), exist_ok=True)


def append_trimmed(line):
    lines = []
    if os.path.exists(LOG_FP):
        lines = open(LOG_FP, encoding="utf-8", errors="replace").read().splitlines()
    lines.append(line)
    if len(lines) > MAX_LINES:
        lines = lines[-MAX_LINES:]
    with open(LOG_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    t0 = time.monotonic()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        r = requests.get(URL, timeout=45)
        ms = int((time.monotonic() - t0) * 1000)
        skus = (r.json().get("streams_count") if r.status_code == 200 else "?")
        mode = (r.json().get("stripe_key_mode") if r.status_code == 200 else "?")
        msg = f"[{ts}] [PASS] Render Keep-Alive HTTP {r.status_code} | {ms} ms | SKUs={skus} | Stripe={mode}"
        print(msg)
        append_trimmed(msg)
    except Exception as ex:
        ms = int((time.monotonic() - t0) * 1000)
        msg = f"[{ts}] [WARN] Render Keep-Alive Error ({ms} ms): {str(ex)[:120]}"
        print(msg)
        append_trimmed(msg)
        sys.exit(1)


if __name__ == "__main__":
    main()
