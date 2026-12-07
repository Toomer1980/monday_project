import os, subprocess, sys, webbrowser, requests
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
for u in ("https://printify.com/app/account/api", "https://developer.x.com/en/portal/dashboard", "https://developers.facebook.com/apps/"):
    webbrowser.open(u)
lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
print("\n=== LOCAL .env VAULT (GIT-IGNORED | ENTER TO SKIP) ===")
for k, lbl in KEYS:
    val = input(f"  {lbl}: ").strip()
    if not val:
        continue
    hit = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith(k + "="):
            lines[i] = f"{k}={val}"
            hit = True
            break
    if not hit:
        lines.append(f"{k}={val}")
    print(f"    [SAVED] {k}")
open(ENV_FP, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "printify_auto_fulfiller.py")], cwd=ROOT)
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "short_syndicator_x_reels.py"), "--publish"], cwd=ROOT)