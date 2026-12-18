import ast
import importlib
import os
import py_compile
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ORCH_FP = os.path.join(ROOT, "modules", "sovereign_100pt_autonomous_orchestrator.py")
HUB_FP  = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
INIT_FP = os.path.join(ROOT, "modules", "__init__.py")
CG_FP   = os.path.join(ROOT, "cloud_gateway.py")
RC_FP   = os.path.join(ROOT, "requirements_cloud.txt")
BAK_DIR = os.path.join(ROOT, "backups", "fix99_bak")
os.makedirs(BAK_DIR, exist_ok=True)

# 1. Revert mangled regex creationflags injections in D9-81..89 & apply safe subprocess wrapper
if os.path.exists(ORCH_FP):
    shutil.copy2(ORCH_FP, os.path.join(BAK_DIR, "sovereign_100pt_autonomous_orchestrator.py.bak"))
    s = open(ORCH_FP, encoding="utf-8-sig", errors="replace").read()
    s = re.sub(r",\s*creationflags=_NO_WIN_FLAG\)", ")", s)
    s = re.sub(r"^_NO_WIN_FLAG\s*=.*\r?\n", "", s, flags=re.M)
    nowin_hdr = (
        "import subprocess as _sv_sp\n"
        "_SV_NOWIN = getattr(_sv_sp, 'CREATE_NO_WINDOW', 0)\n"
        "if _SV_NOWIN and not getattr(_sv_sp, '_sv_nowin_patched', False):\n"
        "    _orig_run, _orig_co = _sv_sp.run, _sv_sp.check_output\n"
        "    _sv_sp.run = lambda *a, **kw: _orig_run(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})\n"
        "    _sv_sp.check_output = lambda *a, **kw: _orig_co(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})\n"
        "    _sv_sp._sv_nowin_patched = True\n"
    )
    if "_sv_nowin_patched" not in s:
        s = nowin_hdr + s
    with open(ORCH_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    py_compile.compile(ORCH_FP, doraise=True)
    print("  [FIXED] sovereign_100pt_autonomous_orchestrator.py -> D9-81..89 restored & silenced.")

# 2. Ensure modules/__init__.py exists for Linux Gunicorn on Render
if not os.path.exists(INIT_FP):
    with open(INIT_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write("# SovereignCore modules package\n")
    print("  [CREATED] modules/__init__.py")

# 3. Sync requirements_cloud.txt from revenue_streams_hub.py AST (Linux-safe only)
PKG_MAP = {
    "flask": "flask", "flask_cors": "flask-cors", "flask_socketio": "flask-socketio",
    "werkzeug": "werkzeug", "gunicorn": "gunicorn", "stripe": "stripe",
    "requests": "requests", "dotenv": "python-dotenv", "PIL": "Pillow",
    "yaml": "PyYAML", "bs4": "beautifulsoup4", "numpy": "numpy", "jinja2": "Jinja2",
    "google": "google-auth", "googleapiclient": "google-api-python-client",
}
SKIP_MODS = set(getattr(sys, "stdlib_module_names", set())) | {
    "modules", "config", "data", "static", "cloud_gateway",
    "win32api", "win32com", "win32gui", "msvcrt", "winreg", "winsound",
}
discovered = set()
if os.path.exists(HUB_FP):
    tree = ast.parse(open(HUB_FP, encoding="utf-8-sig", errors="replace").read(), filename=HUB_FP)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                t = a.name.split(".")[0]
                if t not in SKIP_MODS:
                    discovered.add(PKG_MAP.get(t, t))
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            t = node.module.split(".")[0]
            if t not in SKIP_MODS:
                discovered.add(PKG_MAP.get(t, t))

win_only = {"pywin32", "pypiwin32", "win32gui", "win32api", "win32com", "comtypes", "winsound", "pywinauto", "wmi"}
old_lines = open(RC_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(RC_FP) else []
cleaned, seen = [], set()
for ln in old_lines:
    st = ln.strip()
    if not st or st.startswith("#"):
        continue
    pkg = re.split(r"[=<>!~;\[\s]", st, maxsplit=1)[0].strip().lower()
    if not pkg or pkg in win_only or "win32" in pkg or "pywin" in pkg or pkg in seen:
        continue
    seen.add(pkg)
    cleaned.append(st)
for req in sorted(discovered | {"flask", "gunicorn", "stripe", "requests", "werkzeug", "python-dotenv"}):
    if req.lower() not in seen and req.lower() not in win_only:
        cleaned.append(req)
        seen.add(req.lower())
with open(RC_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(cleaned) + "\n")
print(f"  [SYNCED] requirements_cloud.txt ({len(cleaned)} Linux packages)")

# 4. Write zero-fail cloud_gateway.py (imports full hub OR falls back cleanly to standalone Apex V5.1)
if os.path.exists(CG_FP):
    shutil.copy2(CG_FP, os.path.join(BAK_DIR, "cloud_gateway.py.bak"))

cg_code = r"""import json
import os
import sys
import traceback
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

BOOT_MODE = "hub"
HUB_IMPORT_ERROR = ""

try:
    from modules.revenue_streams_hub import app  # type: ignore
except Exception as _ex:
    BOOT_MODE = "standalone_apex_v51"
    HUB_IMPORT_ERROR = f"{type(_ex).__name__}: {_ex}"
    print(f"[cloud_gateway] Hub fallback active: {HUB_IMPORT_ERROR}", file=sys.stderr)
    traceback.print_exc()

    from flask import Flask, jsonify, request, send_from_directory
    import stripe

    app = Flask(__name__)

    def _load_catalog():
        for rel in ("config/master_catalog_public.json", "data/master_corporate_catalog.json"):
            fp = os.path.join(ROOT, rel)
            if os.path.exists(fp):
                try:
                    return json.load(open(fp, encoding="utf-8-sig"))
                except Exception:
                    pass
        return {"streams": []}

    def _preview_dir():
        for rel in ("static/previews", "modules/static/previews"):
            d = os.path.join(ROOT, rel)
            if os.path.isdir(d):
                return d
        return os.path.join(ROOT, "static", "previews")

    def _apex_html():
        for rel in ("static/apex_v5_inject.html", "modules/static/apex_v5_inject.html"):
            fp = os.path.join(ROOT, rel)
            if os.path.exists(fp):
                inj = open(fp, encoding="utf-8-sig", errors="replace").read()
                return (
                    "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    "<title>Oracle Systems // Sovereign Apex V5.1</title>"
                    "<style>body{margin:0;background:#02040a;color:#e2e8f0;font-family:system-ui,sans-serif;}</style>"
                    "</head><body>" + inj + "</body></html>"
                )
        return "<!doctype html><html><body><!-- SOVEREIGN_APEX_V51 --><h1>Oracle Systems Catalog</h1></body></html>"

    @app.route("/")
    @app.route("/catalog")
    def _catalog():
        return _apex_html(), 200, {"Content-Type": "text/html; charset=utf-8"}

    @app.route("/api/apex/catalog")
    def _api_apex_catalog():
        streams = _load_catalog().get("streams") or []
        return jsonify({"status": "ok", "apex": "v5.1", "total_skus": len(streams), "streams": streams})

    @app.route("/api/streams/status")
    def _api_streams_status():
        streams = _load_catalog().get("streams") or []
        sk = (os.environ.get("STRIPE_SECRET_KEY") or os.environ.get("STRIPE_LIVE_SECRET_KEY") or "").strip()
        mode = "LIVE" if sk.startswith(("sk_live_", "rk_live_")) else ("TEST" if sk else "UNSET")
        return jsonify({
            "status": "ok",
            "service": "sovereigncore-gateway",
            "boot_mode": BOOT_MODE,
            "streams_count": len(streams),
            "stripe_key_mode": mode,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        })

    @app.route("/previews/<path:filename>")
    def _previews(filename):
        return send_from_directory(_preview_dir(), filename)

    @app.route("/api/checkout", methods=["POST"])
    @app.route("/create-checkout-session", methods=["POST"])
    def _checkout():
        sk = (os.environ.get("STRIPE_SECRET_KEY") or os.environ.get("STRIPE_LIVE_SECRET_KEY") or "").strip()
        if not sk:
            return jsonify({"error": "Stripe key not configured"}), 500
        stripe.api_key = sk
        payload = request.get_json(silent=True) or {}
        sku = str(payload.get("sku") or "").strip().lower()
        qty = max(1, int(payload.get("quantity") or 1))
        item = next((s for s in (_load_catalog().get("streams") or []) if str(s.get("sku") or "").lower() == sku), None)
        if not item:
            return jsonify({"error": f"SKU not found: {sku}"}), 404
        cents = int(item.get("price_cents") or int(round(float(item.get("price_usd") or item.get("price") or 49) * 100)))
        base = request.host_url.rstrip("/")
        kw = {
            "mode": "payment",
            "line_items": [{"price_data": {"currency": "usd", "product_data": {"name": item.get("name") or sku}, "unit_amount": cents}, "quantity": qty}],
            "success_url": f"{base}/catalog?paid=1&sku={sku}",
            "cancel_url": f"{base}/catalog?canceled=1&sku={sku}",
        }
        if sku.startswith("cdx-"):
            kw["shipping_address_collection"] = {"allowed_countries": ["US"]}
            kw["shipping_options"] = [{"shipping_rate_data": {"type": "fixed_amount", "fixed_amount": {"amount": 579, "currency": "usd"}, "display_name": "US Standard Shipping"}}]
        sess = stripe.checkout.Session.create(**kw)
        return jsonify({"url": sess.url, "id": sess.id})

_rules = {r.rule for r in app.url_map.iter_rules()}
if "/api/health" not in _rules:
    @app.route("/api/health")
    def _sovereign_render_health():
        return {"status": "ok", "service": "sovereigncore-gateway", "boot_mode": BOOT_MODE, "hub_error": HUB_IMPORT_ERROR}, 200
"""

with open(CG_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(cg_code)
py_compile.compile(CG_FP, doraise=True)

# 5. Smoke-test cloud_gateway:app locally across all 6 Render & Apex V5.1 routes
if "cloud_gateway" in sys.modules:
    del sys.modules["cloud_gateway"]
cg = importlib.import_module("cloud_gateway")
tc = cg.app.test_client()
for rt in ("/api/health", "/api/streams/status", "/catalog", "/api/apex/catalog", "/previews/CDX-001.jpg", "/previews/CDX-006.jpg"):
    r = tc.get(rt)
    print(f"  [{'PASS' if r.status_code == 200 else 'FAIL'}] {rt:<22} -> HTTP {r.status_code}")
    if r.status_code != 200:
        sys.exit(1)
print(f"  [VERIFIED] Bulletproof cloud_gateway.py ready (local boot_mode={cg.BOOT_MODE}).")
