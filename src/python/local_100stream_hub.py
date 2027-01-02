import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Preload .env secrets (Stripe LIVE key, webhook secret) before importing cloud_gateway
for env_fp in (r"C:\Users\toome\LocalAI_Core\.env", os.path.join(ROOT, ".env")):
    if not os.path.exists(env_fp):
        continue
    for raw in open(env_fp, encoding="utf-8-sig", errors="replace"):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and "xxxx" not in v.lower():
            os.environ.setdefault(k, v)

from cloud_gateway import app  # noqa: E402

if __name__ == "__main__":
    print("[+] Local 100-Stream v4.0 Hub (cloud_gateway) listening on http://127.0.0.1:8010")
    app.run(host="127.0.0.1", port=8010, debug=False, threaded=True)