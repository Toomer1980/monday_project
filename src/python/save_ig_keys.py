import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
for key, label in (("IG_USER_ID", "1) Instagram Business User ID"), ("IG_ACCESS_TOKEN", "2) Instagram Graph Access Token")):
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
