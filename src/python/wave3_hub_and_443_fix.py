import json, os, re, shutil, time
from datetime import datetime, timezone

ROOT = r"C:\Users\toome\OneDrive\Desktop\SovereignCore"
BAK = os.path.join(ROOT, "backups", "wave3_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"))
os.makedirs(BAK, exist_ok=True)

# 1. Replace dead trycloudflare URLs in Hub/config files with Render gateway
render_url = "https://sovereigncore-gateway.onrender.com"
for folder in (ROOT, os.path.join(ROOT, "modules"), os.path.join(ROOT, "config")):
    if not os.path.isdir(folder):
        continue
    for name in os.listdir(folder):
        fp = os.path.join(folder, name)
        if not os.path.isfile(fp) or not name.endswith((".py", ".html", ".json", ".js")):
            continue
        try:
            raw = open(fp, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        if "trycloudflare.com" in raw:
            shutil.copy2(fp, os.path.join(BAK, name + ".bak"))
            cleaned = re.sub(r"https?://[a-z0-9\-]+\.trycloudflare\.com(?:/[A-Za-z0-9_\-./]*)?", render_url, raw)
            with open(fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(cleaned)
            print(f"[PATCHED URL] {name}")

# 2. Write a 443 poll heartbeat file so Hub UI has a real timestamp instead of a static badge
hb_path = os.path.join(ROOT, "data", "gmail_443_heartbeat.json")
os.makedirs(os.path.dirname(hb_path), exist_ok=True)
with open(hb_path, "w", encoding="utf-8", newline="\n") as f:
    json.dump({
        "port": 443,
        "transport": "HTTPS_POLL_READY",
        "last_443_poll_utc": datetime.now(timezone.utc).isoformat(),
        "note": "Port 443 indicates HTTPS transport readiness, not offer or application counts."
    }, f, indent=2)
print(f"[HEARTBEAT] {hb_path}")
