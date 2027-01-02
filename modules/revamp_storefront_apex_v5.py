import importlib
import json
import os
import py_compile
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")

print("=" * 78)
print(" [1/3] WIRING SOVEREIGN APEX V5 INTERACTIVE MARKETPLACE INTO GATEWAY")
print("=" * 78)

src = open(HUB_FP, encoding="utf-8-sig").read()
src = re.sub(r"\n?# === SOVEREIGN_SAFE_HOOKS_V[345] ===[\s\S]*?# === END_SOVEREIGN_SAFE_HOOKS_V[345] ===\n?", "\n", src)
src = src.replace("_create_stripe_checkout_with_codex_shipping(stripe, ", "stripe.checkout.Session.create(")

safe_v5 = r'''
# === SOVEREIGN_SAFE_HOOKS_V5 ===
def _create_stripe_checkout_with_codex_shipping(stripe_mod, **kwargs):
    meta = kwargs.get("metadata") or {}
    sku = str(meta.get("sku") or "").upper()
    if sku.startswith("CDX-"):
        kwargs.setdefault("shipping_address_collection", {"allowed_countries": ["US", "CA", "GB", "AU"]})
        kwargs["shipping_options"] = [{
            "shipping_rate_data": {
                "type": "fixed_amount",
                "fixed_amount": {"amount": 579, "currency": "usd"},
                "display_name": "Standard Printify US Shipping",
                "delivery_estimate": {
                    "minimum": {"unit": "business_day", "value": 3},
                    "maximum": {"unit": "business_day", "value": 7},
                },
            }
        }]
    return stripe_mod.checkout.Session.create(**kwargs)


def _load_sovereign_apex_v5_html():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for rel in (os.path.join("static", "apex_v5_inject.html"), os.path.join("modules", "static", "apex_v5_inject.html")):
        fp = os.path.join(base, rel)
        if os.path.exists(fp):
            try:
                return open(fp, encoding="utf-8-sig").read()
            except Exception:
                pass
    return ""


def _register_sovereign_v5_hooks(flask_app):
    from flask import jsonify as _jsonify, request as _req, send_from_directory as _sfd
    _base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _pdir = os.path.join(_base, "static", "previews")
    _cat_fp = os.path.join(_base, "config", "master_catalog_public.json")

    if "_serve_sovereign_previews_v5" not in flask_app.view_functions:
        @flask_app.route("/previews/<path:filename>", endpoint="_serve_sovereign_previews_v5")
        def _serve_sovereign_previews_v5(filename):
            return _sfd(_pdir, filename)

    if "_serve_sovereign_static_previews_v5" not in flask_app.view_functions:
        @flask_app.route("/static/previews/<path:filename>", endpoint="_serve_sovereign_static_previews_v5")
        def _serve_sovereign_static_previews_v5(filename):
            return _sfd(_pdir, filename)

    if "_serve_apex_catalog_json_v5" not in flask_app.view_functions:
        @flask_app.route("/api/apex/catalog", endpoint="_serve_apex_catalog_json_v5")
        def _serve_apex_catalog_json_v5():
            try:
                data = json.load(open(_cat_fp, encoding="utf-8-sig"))
            except Exception:
                data = {"streams": [], "total_skus": 0}
            return _jsonify({"total_skus": len(data.get("streams") or []), "streams": data.get("streams") or []})

    @flask_app.after_request
    def _inject_sovereign_apex_v5(resp):
        try:
            if _req.path in ("/", "/catalog") and resp.mimetype == "text/html":
                html = resp.get_data(as_text=True)
                if "SOVEREIGN_APEX_V5" not in html and "</head>" in html:
                    snippet = _load_sovereign_apex_v5_html()
                    if snippet:
                        resp.set_data(html.replace("</head>", snippet + "\n</head>", 1))
        except Exception:
            pass
        return resp


_register_sovereign_v5_hooks(app)
# === END_SOVEREIGN_SAFE_HOOKS_V5 ===
'''

main_match = re.search(r'^if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src, flags=re.M)
if main_match:
    patched = src[:main_match.start()] + safe_v5 + "\n" + src[main_match.start():]
else:
    patched = src + "\n" + safe_v5 + "\n"
patched = patched.replace("stripe.checkout.Session.create(", "_create_stripe_checkout_with_codex_shipping(stripe, ")

with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(patched)
py_compile.compile(HUB_FP, doraise=True)

# Strict local Flask smoke test BEFORE pushing to Render (zero 500s possible)
sys.path.insert(0, ROOT)
mod = importlib.import_module("modules.revenue_streams_hub")
mod.app.config["TESTING"] = True
mod.app.config["PROPAGATE_EXCEPTIONS"] = True
tc = mod.app.test_client()

for route in ("/", "/catalog", "/api/apex/catalog", "/api/streams/status", "/previews/CDX-001.jpg", "/previews/vault_ep06.jpg"):
    r = tc.get(route)
    extra = ""
    if route == "/catalog":
        txt = r.get_data(as_text=True)
        extra = f" | ApexV5={'SOVEREIGN_APEX_V5' in txt} | V4Marker={'SOVEREIGN_VISUAL_UPGRADE_V4' in txt} | Bytes={len(txt)}"
    elif route == "/api/apex/catalog":
        j = r.get_json()
        extra = f" | LiveSKUs={j.get('total_skus')}"
    print(f"  [LOCAL VERIFIED] {route:<24} -> HTTP {r.status_code}{extra}")
    if r.status_code != 200:
        sys.exit(1)

print("  [PASS] Sovereign Apex V5 compiled and passed 6/6 local route checks!")
