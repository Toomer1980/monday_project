import os
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")

raw = subprocess.check_output(
    ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], text=True
)
tok = "".join(raw.split())
if not tok.startswith("EAA"):
    print("[ERR] Clipboard does not contain a Meta Access Token (starts with EAA).")
    print("      Generate a token in Graph API Explorer, click Copy, then re-run.")
    sys.exit(1)

# Auto-detect Meta App ID from the token
app_r = requests.get("https://graph.facebook.com/v21.0/app", params={"fields": "id,name", "access_token": tok}, timeout=15)
app_id = app_r.json().get("id", "") if app_r.status_code == 200 else ""
app_name = app_r.json().get("name", "Meta App") if app_r.status_code == 200 else "Meta App"
print(f"[META APP] {app_name} (ID={app_id})")

# Optional: exchange 1-hour token for 60-day long-lived token (recommended for Jan 22 - Mar 22)
if app_id:
    app_sec = "".join(input("  Optional Meta App Secret for 60-day token (Enter to skip): ").split())
    if app_sec:
        ex = requests.get(
            "https://graph.facebook.com/v21.0/oauth/access_token",
            params={
                "grant_type": "fb_exchange_token",
                "client_id": app_id,
                "client_secret": app_sec,
                "fb_exchange_token": tok,
            },
            timeout=20,
        )
        if ex.status_code == 200 and ex.json().get("access_token"):
            tok = ex.json()["access_token"]
            days = round(int(ex.json().get("expires_in", 5184000)) / 86400, 1)
            print(f"  [EXCHANGED] Long-lived token active (~{days} days)")
        else:
            print(f"  [WARN] Long-lived exchange skipped (HTTP {ex.status_code}): {ex.text[:140]}")

# Query linked Facebook Pages for Instagram Business Account ID
pg = requests.get(
    "https://graph.facebook.com/v21.0/me/accounts",
    params={"fields": "id,name,instagram_business_account{id,username}", "access_token": tok},
    timeout=20,
)
if pg.status_code != 200:
    print(f"[FAIL] /me/accounts HTTP {pg.status_code}: {pg.text[:200]}")
    sys.exit(1)

pages = pg.json().get("data") or []
ig_id, ig_user = "", ""
for p in pages:
    iba = p.get("instagram_business_account") or {}
    if iba.get("id"):
        ig_id = str(iba["id"])
        ig_user = iba.get("username", "OK")
        print(f"[FOUND IG] Page='{p.get('name')}' -> IG_USER_ID={ig_id} (@{ig_user})")
        break

if not ig_id:
    print(f"[WARN] Found {len(pages)} Facebook Page(s), but none returned an instagram_business_account.")
    print("       Make sure: 1) instagram_basic + instagram_content_publish are selected in Graph API Explorer,")
    print("       2) your Instagram account is switched to Professional/Business and linked to your Facebook Page.")
    sys.exit(1)

lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []

def upsert(key, val):
    for i, ln in enumerate(lines):
        if ln.strip().startswith(key + "="):
            lines[i] = f"{key}={val}"
            return
    lines.append(f"{key}={val}")

upsert("IG_USER_ID", ig_id)
upsert("IG_ACCESS_TOKEN", tok)
with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

print(f"[SAVED] IG_USER_ID={ig_id} and IG_ACCESS_TOKEN -> .env")
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "verify_live_keys.py")], cwd=ROOT)
