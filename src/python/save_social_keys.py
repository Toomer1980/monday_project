import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
KEYS = [
    ("X_API_KEY",       "1) X API Consumer Key"),
    ("X_API_SECRET",    "2) X API Consumer Secret"),
    ("X_ACCESS_TOKEN",  "3) X Access Token"),
    ("X_ACCESS_SECRET", "4) X Access Token Secret"),
    ("IG_USER_ID",      "5) Instagram Business User ID (Enter to skip)"),
    ("IG_ACCESS_TOKEN", "6) Instagram Graph Access Token (Enter to skip)"),
]

lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
for key, label in KEYS:
    val = "".join(input(f"  {label}: ").split())
    if not val:
        continue
    hit = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith(key + "="):
            lines[i] = f"{key}={val}"
            hit = True
            break
    if not hit:
        lines.append(f"{key}={val}")
    print(f"    [SAVED] {key}")

with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

subprocess.run([sys.executable, os.path.join(ROOT, "modules", "verify_live_keys.py")], cwd=ROOT)
