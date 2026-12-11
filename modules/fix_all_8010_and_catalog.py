import ast
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PUB_CAT = os.path.join(ROOT, "config", "master_catalog_public.json")
MAS_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")

CODEX_PRICES = {
    "CDX-001": 28, "CDX-002": 29, "CDX-003": 31,
    "CDX-004": 34, "CDX-005": 39, "CDX-006": 47,
}

print("=" * 74)
print(" 1. RESTORING 116-SKU CATALOG & FIXING revenue_streams_hub.py")
print("=" * 74)

# A. Restore config/master_catalog_public.json from commit 2b401903 if it has < 50 SKUs
cur_streams = []
if os.path.exists(PUB_CAT):
    try:
        cur_streams = (json.load(open(PUB_CAT, encoding="utf-8-sig")).get("streams") or [])
    except Exception:
        cur_streams = []

if len(cur_streams) < 50:
    restored = None
    for ref in ("2b401903:config/master_catalog_public.json", "a8ce8615:config/master_catalog_public.json"):
        try:
            raw = subprocess.check_output(["git", "show", ref], cwd=ROOT, text=True, encoding="utf-8", errors="replace")
            obj = json.loads(raw)
            if len(obj.get("streams") or []) >= 50:
                restored = obj
                print(f"  [RESTORED CATALOG] Loaded {len(obj['streams'])} SKUs from git {ref}")
                break
        except Exception:
            pass
    if restored is None:
        bak_pub = r"C:\SovereignCore_Backup\config\master_catalog_public.json"
        if os.path.exists(bak_pub):
            obj = json.load(open(bak_pub, encoding="utf-8-sig"))
            if len(obj.get("streams") or []) >= 50:
                restored = obj
                print(f"  [RESTORED CATALOG] Loaded {len(obj['streams'])} SKUs from off-OneDrive backup")
    if restored is None:
        print("  [ABORT] Could not find 116-SKU catalog backup in git or C:\\SovereignCore_Backup.")
        sys.exit(1)
    cat = restored
else:
    cat = json.load(open(PUB_CAT, encoding="utf-8-sig"))
    print(f"  [OK CATALOG] config/master_catalog_public.json already has {len(cur_streams)} SKUs")

# Ensure CDX-001..CDX-006 all have exact prices (fixes $0 SVG badges)
for s in (cat.get("streams") or []):
    sku = str(s.get("sku") or "").upper()
    if sku in CODEX_PRICES:
        p = CODEX_PRICES[sku]
        s["price_usd"] = p
        s["price"] = p
        s["one_time_usd"] = p

cat["total_skus"] = len(cat.get("streams") or [])
os.makedirs(os.path.dirname(MAS_CAT), exist_ok=True)
with open(PUB_CAT, "w", encoding="utf-8", newline="\n") as f:
    json.dump(cat, f, indent=2)
shutil.copy2(PUB_CAT, MAS_CAT)
print(f"  [SYNCED] Both public & master catalog locked at {cat['total_skus']} SKUs (CDX-001..006 priced $28-$47)")

# B. Cleanly strip all prior hook blocks AND any orphan _register_sovereign_v3_hooks(app) calls
src = open(HUB_FP, encoding="utf-8-sig").read()
src = re.sub(r"<style>\s*/\*\s*SOVEREIGN_VISUAL_UPGRADE_V2\s*\*/[\s\S]*?</script>\s*", "", src)
src = re.sub(r"\n?# === SOVEREIGN_SAFE_HOOKS_V3 ===[\s\S]*?# === END_SOVEREIGN_SAFE_HOOKS_V3 ===\n?", "\n", src)
src = re.sub(r"\n?# CODEX_BUYER_SHIPPING_579[\s\S]*?return stripe_mod\.checkout\.Session\.create\(\*\*kwargs\)\n+", "\n", src)
src = re.sub(r"^\s*_register_sovereign_v3_hooks\s*\([^)]*\)\s*$", "", src, flags=re.M)
src = src.replace("_create_stripe_checkout_with_codex_shipping(stripe, ", "stripe.checkout.Session.create(")

# Validate clean AST before reinserting
ast.parse(src)

# Fix SVG price fallback chain so CDX-004..006 always display exact price
fallback_expr = (
    'item.get("price_usd") or item.get("one_time_usd") or item.get("price") '
    'or item.get("monthly_usd") or {"CDX-001":28,"CDX-002":29,"CDX-003":31,"CDX-004":34,"CDX-005":39,"CDX-006":47}.get(sku.upper(), 0)'
)
src = src.replace('price = item.get("price_usd") or item.get("price") or 0', f"price = {fallback_expr}")

safe_block = r'''
# === SOVEREIGN_SAFE_HOOKS_V3 ===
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


SOVEREIGN_VISUAL_UPGRADE_V2_HTML = r"""
<style>
/* SOVEREIGN_VISUAL_UPGRADE_V2 */
body { background: radial-gradient(circle at 20% 0%, #0f1b2e 0%, #060913 60%, #03050a 100%) !important; color: #f1f5f9 !important; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif !important; }
.sv-hero-strip { max-width: 1240px; margin: 18px auto 24px auto; padding: 20px; border-radius: 16px; background: linear-gradient(135deg, rgba(15,23,42,0.92), rgba(8,47,73,0.65)); border: 1px solid rgba(56,189,248,0.35); box-shadow: 0 20px 50px rgba(0,0,0,0.55); }
.sv-hero-title { font-size: 13px; letter-spacing: 0.16em; text-transform: uppercase; color: #38bdf8; font-weight: 700; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
.sv-preview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
.sv-prev-card { position: relative; border-radius: 12px; overflow: hidden; border: 1px solid rgba(148,163,184,0.22); background: #0b1120; transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease; }
.sv-prev-card:hover { transform: translateY(-4px); border-color: #38bdf8; box-shadow: 0 12px 30px rgba(56,189,248,0.25); }
.sv-prev-card img { width: 100%; height: 150px; object-fit: cover; display: block; }
.sv-prev-cap { padding: 10px 12px; font-size: 12px; font-weight: 600; color: #e2e8f0; display: flex; justify-content: space-between; }
.sv-badge { background: rgba(52,211,153,0.16); color: #34d399; border: 1px solid rgba(52,211,153,0.4); padding: 2px 7px; border-radius: 999px; font-size: 10px; }
</style>
<script>
window.addEventListener('DOMContentLoaded', function() {
  if (document.getElementById('sv4kHero')) return;
  var sec = document.createElement('section');
  sec.id = 'sv4kHero';
  sec.className = 'sv-hero-strip';
  sec.innerHTML = '<div class="sv-hero-title"><span>ORACLE SYSTEMS // 4K UHD &amp; FIBONACCI COLLECTOR PREVIEWS</span><span class="sv-badge">LIVE STRIPE + PRINTIFY</span></div>' +
    '<div class="sv-preview-grid">' +
    '<div class="sv-prev-card"><img src="/static/previews/vault_ep06.jpg" alt="4K Master Ep06"/><div class="sv-prev-cap"><span>4K UHD 4D Alignment</span><span class="sv-badge">3840x2160</span></div></div>' +
    '<div class="sv-prev-card"><img src="/static/previews/vault_ep07.jpg" alt="4K Master Ep07"/><div class="sv-prev-cap"><span>Studio VFX Pack</span><span class="sv-badge">$499</span></div></div>' +
    '<div class="sv-prev-card"><img src="/static/previews/CDX-001.jpg" alt="CDX-001 Drop"/><div class="sv-prev-cap"><span>CDX-001 Collector Tee</span><span class="sv-badge">Cap 144</span></div></div>' +
    '<div class="sv-prev-card"><img src="/static/previews/CDX-006.jpg" alt="CDX-006 Drop"/><div class="sv-prev-cap"><span>CDX-006 Apex Edition</span><span class="sv-badge">Cap 1597</span></div></div>' +
    '</div>';
  var anchor = document.querySelector('main, .container, .catalog-grid, #catalog') || document.body.firstChild;
  if (anchor && anchor.parentNode) { anchor.parentNode.insertBefore(sec, anchor); }
  document.querySelectorAll('img').forEach(function(im) {
    var m = (im.src || '').match(/(CDX-00[1-6])/i);
    if (m) { im.src = '/static/previews/' + m[1].toUpperCase() + '.jpg'; }
  });
});
</script>
"""


def _register_sovereign_v3_hooks(flask_app):
    from flask import request as _req, send_from_directory as _sfd
    if "_serve_sovereign_previews_v3" not in flask_app.view_functions:
        @flask_app.route("/static/previews/<path:filename>", endpoint="_serve_sovereign_previews_v3")
        def _serve_sovereign_previews_v3(filename):
            return _sfd(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "previews"), filename)

    @flask_app.after_request
    def _inject_sovereign_visual_v2(resp):
        try:
            if _req.path in ("/", "/catalog") and resp.mimetype == "text/html":
                html = resp.get_data(as_text=True)
                if "SOVEREIGN_VISUAL_UPGRADE_V2" not in html and "</head>" in html:
                    resp.set_data(html.replace("</head>", SOVEREIGN_VISUAL_UPGRADE_V2_HTML + "</head>", 1))
        except Exception:
            pass
        return resp


_register_sovereign_v3_hooks(app)
# === END_SOVEREIGN_SAFE_HOOKS_V3 ===
'''

# Place block right before `if __name__ == "__main__":` (so `app` is guaranteed defined)
main_match = re.search(r'^if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src, flags=re.M)
if main_match:
    idx = main_match.start()
    patched = src[:idx] + safe_block + "\n" + src[idx:]
else:
    patched = src + "\n" + safe_block + "\n"

patched = patched.replace("stripe.checkout.Session.create(", "_create_stripe_checkout_with_codex_shipping(stripe, ")
with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(patched)

py_compile.compile(HUB_FP, doraise=True)
sys.path.insert(0, ROOT)
import importlib
mod = importlib.import_module("modules.revenue_streams_hub")
tc = mod.app.test_client()
st = tc.get("/api/streams/status").get_json()
print(f"  [IMPORT PASS] revenue_streams_hub loaded cleanly | SKUs={st.get('streams_count')} | Stripe={st.get('stripe_key_mode')}")
print("=" * 74)
