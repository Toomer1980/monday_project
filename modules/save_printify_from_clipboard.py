_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import os, subprocess, sys, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")

raw = subprocess.check_output(
    ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], text=True
, creationflags=_NO_WIN_FLAG)
tok = "".join(raw.split())
if not tok.startswith("eyJ"):
    print("[ERR] Clipboard does not hold a Printify JWT token. Click 'Copy to clipboard' in Printify and re-run.")
    sys.exit(1)

r = requests.get(
    "https://api.printify.com/v1/shops.json",
    headers={"Authorization": "Bearer " + tok, "User-Agent": "OracleSystems/1.0"},
    timeout=15,
)
if r.status_code != 200:
    print(f"[FAIL] Printify HTTP {r.status_code}: {r.text[:160]}")
    sys.exit(1)

shops = r.json() if isinstance(r.json(), list) else []
shop_id = str(shops[0]["id"]) if shops else ""
shop_name = shops[0].get("title", "Unnamed") if shops else "None"

lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []

def upsert(key, val):
    if not val:
        return
    for i, ln in enumerate(lines):
        if ln.strip().startswith(key + "="):
            lines[i] = f"{key}={val}"
            return
    lines.append(f"{key}={val}")

upsert("PRINTIFY_API_TOKEN", tok)
upsert("PRINTIFY_SHOP_ID", shop_id)

with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

print(f"[PASS] Saved PRINTIFY_API_TOKEN and PRINTIFY_SHOP_ID={shop_id} ({shop_name})")
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "printify_auto_fulfiller.py")], cwd=ROOT)
