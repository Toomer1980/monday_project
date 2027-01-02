import importlib
import os
import py_compile
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CG_FP = os.path.join(ROOT, "cloud_gateway.py")
RC_FP = os.path.join(ROOT, "requirements_cloud.txt")
BAK_DIR = os.path.join(ROOT, "backups", "render_bridge_bak")
os.makedirs(BAK_DIR, exist_ok=True)

# 1. Backup existing cloud_gateway.py & requirements_cloud.txt
for fp in (CG_FP, RC_FP):
    if os.path.exists(fp):
        shutil.copy2(fp, os.path.join(BAK_DIR, os.path.basename(fp) + ".bak"))

# 2. Write clean cloud_gateway.py exporting the verified Apex V5.1 hub + /api/health
cg_code = '''import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.revenue_streams_hub import app  # noqa: E402

_existing_rules = {r.rule for r in app.url_map.iter_rules()}
if "/api/health" not in _existing_rules:
    @app.route("/api/health")
    def _sovereign_render_health():
        return {"status": "ok", "service": "sovereigncore-gateway", "apex": "v5.1"}, 200
'''
with open(CG_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(cg_code)
py_compile.compile(CG_FP, doraise=True)

# 3. Ensure requirements_cloud.txt has all Linux-safe dependencies for revenue_streams_hub
win_only = {"pywin32", "pypiwin32", "win32gui", "win32api", "win32com", "comtypes", "winsound", "pywinauto", "wmi"}
lines = open(RC_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(RC_FP) else []
cleaned, seen = [], set()
for ln in lines:
    s = ln.strip()
    if not s or s.startswith("#"):
        continue
    pkg = re.split(r"[=<>!~;\[\s]", s, maxsplit=1)[0].strip().lower()
    if not pkg or pkg in win_only or "win32" in pkg or "pywin" in pkg or pkg in seen:
        continue
    seen.add(pkg)
    cleaned.append(s)
for must in ("flask", "gunicorn", "stripe", "requests", "werkzeug", "python-dotenv"):
    if must not in seen:
        cleaned.append(must)
        seen.add(must)
with open(RC_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(cleaned) + "\n")

# 4. Smoke-test cloud_gateway:app locally across EVERY Render & audit route before pushing
if "cloud_gateway" in sys.modules:
    del sys.modules["cloud_gateway"]
cg = importlib.import_module("cloud_gateway")
tc = cg.app.test_client()
checks = [
    ("/api/health", None),
    ("/api/streams/status", None),
    ("/catalog", "SOVEREIGN_APEX_V51"),
    ("/api/apex/catalog", "total_skus"),
    ("/previews/CDX-001.jpg", None),
    ("/previews/CDX-006.jpg", None),
]
all_ok = True
for rt, marker in checks:
    r = tc.get(rt)
    ok = (r.status_code == 200)
    if ok and marker:
        ok = marker in r.get_data(as_text=True)
    print(f"  [{'PASS' if ok else 'FAIL'}] cloud_gateway:app {rt:<24} -> HTTP {r.status_code}")
    if not ok:
        all_ok = False

if not all_ok:
    # Roll back if local verification failed
    shutil.copy2(os.path.join(BAK_DIR, "cloud_gateway.py.bak"), CG_FP)
    print("  [ABORTED] Local verification failed; rolled back cloud_gateway.py.")
    sys.exit(1)
print("  [VERIFIED] cloud_gateway:app passes 6/6 Render & Apex V5.1 checks!")
