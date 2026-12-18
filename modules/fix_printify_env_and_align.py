import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")

lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
fixed = False
found = False
for i, ln in enumerate(lines):
    if ln.strip().startswith("PRINTIFY_SHOP_ID="):
        found = True
        val = ln.split("=", 1)[1].strip().strip('"').strip("'")
        if not val.isdigit():
            lines[i] = "PRINTIFY_SHOP_ID=30053223"
            fixed = True
            print(f"  [FIXED .env] PRINTIFY_SHOP_ID='{val}' -> 30053223")
if not found:
    lines.append("PRINTIFY_SHOP_ID=30053223")
    fixed = True
    print("  [ADDED .env] PRINTIFY_SHOP_ID=30053223")

if fixed:
    with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
else:
    print("  [OK .env] PRINTIFY_SHOP_ID already numeric.")

subprocess.run([sys.executable, os.path.join(ROOT, "modules", "sync_printify_variant_skus.py")], cwd=ROOT)
