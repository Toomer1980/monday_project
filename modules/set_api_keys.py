import os, webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
KEYS = [
    ("PRINTIFY_API_TOKEN", "1) Printify Personal Access Token"),
    ("PRINTIFY_SHOP_ID",   "2) Printify Shop ID (numeric)"),
    ("X_API_KEY",          "3) X (Twitter) API Consumer Key"),
    ("X_API_SECRET",       "4) X (Twitter) API Consumer Secret"),
    ("X_ACCESS_TOKEN",     "5) X (Twitter) Access Token"),
    ("X_ACCESS_SECRET",    "6) X (Twitter) Access Token Secret"),
    ("IG_USER_ID",         "7) Instagram Business User ID"),
    ("IG_ACCESS_TOKEN",    "8) Instagram Graph Access Token"),
]

print("=== OPENING API TOKEN PORTALS IN BROWSER ===")
for url in (
    "https://printify.com/app/account/api",
    "https://developer.x.com/en/portal/dashboard",
    "https://developers.facebook.com/apps/",
):
    webbrowser.open(url)

lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
print("\n=== LOCAL .env VAULT (GIT-IGNORED | PRESS ENTER TO SKIP/KEEP) ===")
for key, label in KEYS:
    val = input(f"  {label}: ").strip()
    if not val:
        continue
    updated = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith(key + "="):
            lines[i] = f"{key}={val}"
            updated = True
            break
    if not updated:
        lines.append(f"{key}={val}")
    print(f"    [SAVED] {key}")

with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
