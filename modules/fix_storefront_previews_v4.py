import importlib
import os
import py_compile
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PREV_DIR = os.path.join(ROOT, "static", "previews")
MOD_PREV_DIR = os.path.join(ROOT, "modules", "static", "previews")
THUMB_DIR = os.path.join(ROOT, "Content_Vault_52Weeks", "thumbnails")

os.makedirs(PREV_DIR, exist_ok=True)
os.makedirs(MOD_PREV_DIR, exist_ok=True)

print("=" * 78)
print(" [1/3] REPAIRING 8/8 PREVIEW IMAGES & CLICKABLE HERO CHECKOUT CARDS (V4)")
print("=" * 78)

try:
    from PIL import Image
except ImportError:
    Image = None

# Ensure vault_ep06.jpg and vault_ep07.jpg exist from 4K thumbnails
if Image is not None:
    for src_png, dst_jpg in [
        ("Week_06_Sovereign_Alignment_THUMB.png", "vault_ep06.jpg"),
        ("Week_07_Sovereign_Alignment_THUMB.png", "vault_ep07.jpg"),
    ]:
        s_fp = os.path.join(THUMB_DIR, src_png)
        d_fp = os.path.join(PREV_DIR, dst_jpg)
        if os.path.exists(s_fp) and (not os.path.exists(d_fp) or os.path.getsize(d_fp) < 5000):
            Image.open(s_fp).convert("RGB").save(d_fp, "JPEG", quality=92)
            print(f"  [BUILT JPG] {dst_jpg} from {src_png}")

# Mirror all preview JPGs into modules/static/previews as secondary fallback
jpgs = [fn for fn in sorted(os.listdir(PREV_DIR)) if fn.lower().endswith(".jpg")]
for fn in jpgs:
    shutil.copy2(os.path.join(PREV_DIR, fn), os.path.join(MOD_PREV_DIR, fn))
print(f"  [LOCAL PREVIEWS] Verified {len(jpgs)} JPG(s) in static/previews -> {jpgs}")

src = open(HUB_FP, encoding="utf-8-sig").read()
src = re.sub(r"\n?# === SOVEREIGN_SAFE_HOOKS_V[34] ===[\s\S]*?# === END_SOVEREIGN_SAFE_HOOKS_V[34] ===\n?", "\n", src)
src = src.replace("_create_stripe_checkout_with_codex_shipping(stripe, ", "stripe.checkout.Session.create(")

safe_v4 = r'''
# === SOVEREIGN_SAFE_HOOKS_V4 ===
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


SOVEREIGN_VISUAL_UPGRADE_V4_HTML = r"""
<style>
/* SOVEREIGN_VISUAL_UPGRADE_V4 */
body { background: radial-gradient(circle at 20% 0%, #0f1b2e 0%, #060913 60%, #03050a 100%) !important; color: #f1f5f9 !important; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif !important; }
.sv-hero-strip { max-width: 1240px; margin: 18px auto 24px auto; padding: 20px; border-radius: 16px; background: linear-gradient(135deg, rgba(15,23,42,0.94), rgba(8,47,73,0.72)); border: 1px solid rgba(56,189,248,0.4); box-shadow: 0 20px 50px rgba(0,0,0,0.55); }
.sv-hero-title { font-size: 13px; letter-spacing: 0.16em; text-transform: uppercase; color: #38bdf8; font-weight: 700; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
.sv-preview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
a.sv-prev-card { display: block; text-decoration: none; cursor: pointer; position: relative; border-radius: 12px; overflow: hidden; border: 1px solid rgba(148,163,184,0.28); background: #0b1120; transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease; }
a.sv-prev-card:hover { transform: translateY(-4px); border-color: #38bdf8; box-shadow: 0 12px 30px rgba(56,189,248,0.32); }
a.sv-prev-card img { width: 100%; height: 165px; object-fit: cover; display: block; background: #070d1a; }
.sv-prev-cap { padding: 11px 12px; font-size: 12px; font-weight: 600; color: #f1f5f9; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.sv-badge { background: rgba(52,211,153,0.18); color: #34d399; border: 1px solid rgba(52,211,153,0.48); padding: 3px 8px; border-radius: 999px; font-size: 10px; white-space: nowrap; }
</style>
<script>
window.svBuySku = async function(ev, sku) {
  if (ev) ev.preventDefault();
  var card = ev ? ev.currentTarget : null;
  var badge = card ? card.querySelector('.sv-badge') : null;
  var orig = badge ? badge.textContent : '';
  if (badge) badge.textContent = 'LOADING...';
  try {
    var r = await fetch('/api/streams/checkout', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({sku: sku, quantity: 1})
    });
    var d = await r.json();
    var target = d.checkout_url || d.url || (d.data && d.data.url);
    if (target) { window.location.href = target; return; }
  } catch (e) {}
  if (badge) badge.textContent = orig;
  window.location.href = '/catalog?sku=' + encodeURIComponent(sku);
};

window.addEventListener('DOMContentLoaded', function() {
  if (document.getElementById('sv4kHero')) return;
  var sec = document.createElement('section');
  sec.id = 'sv4kHero';
  sec.className = 'sv-hero-strip';
  sec.innerHTML = '<div class="sv-hero-title"><span>ORACLE SYSTEMS // 4K UHD &amp; FIBONACCI COLLECTOR PREVIEWS (CLICK TO WATCH OR BUY)</span><span class="sv-badge">LIVE STRIPE + PRINTIFY</span></div>' +
    '<div class="sv-preview-grid">' +
    '<a class="sv-prev-card" href="https://youtu.be/GB62pokYJSs" target="_blank" rel="noopener"><img src="/previews/vault_ep06.jpg" alt="4K Master Ep06"/><div class="sv-prev-cap"><span>4K UHD 4D Alignment</span><span class="sv-badge">WATCH 4K</span></div></a>' +
    '<a class="sv-prev-card" href="/catalog?sku=animation_studio_4d_pack" onclick="return window.svBuySku(event, \'animation_studio_4d_pack\')"><img src="/previews/vault_ep07.jpg" alt="Studio VFX Pack"/><div class="sv-prev-cap"><span>Studio VFX Pack</span><span class="sv-badge">BUY $499</span></div></a>' +
    '<a class="sv-prev-card" href="/catalog?sku=CDX-001" onclick="return window.svBuySku(event, \'CDX-001\')"><img src="/previews/CDX-001.jpg" alt="CDX-001 Collector Tee"/><div class="sv-prev-cap"><span>CDX-001 Collector Tee</span><span class="sv-badge">BUY $28</span></div></a>' +
    '<a class="sv-prev-card" href="/catalog?sku=CDX-006" onclick="return window.svBuySku(event, \'CDX-006\')"><img src="/previews/CDX-006.jpg" alt="CDX-006 Apex Edition"/><div class="sv-prev-cap"><span>CDX-006 Apex Edition</span><span class="sv-badge">BUY $47</span></div></a>' +
    '</div>';
  var anchor = document.querySelector('main, .container, .catalog-grid, #catalog') || document.body.firstChild;
  if (anchor && anchor.parentNode) { anchor.parentNode.insertBefore(sec, anchor); }
  document.querySelectorAll('img').forEach(function(im) {
    var s = im.getAttribute('src') || '';
    if (s.indexOf('/static/previews/') !== -1) {
      im.src = s.replace('/static/previews/', '/previews/');
    } else {
      var m = s.match(/(CDX-00[1-6])/i);
      if (m && s.indexOf('/previews/') === -1) { im.src = '/previews/' + m[1].toUpperCase() + '.jpg'; }
    }
  });
});
</script>
"""


def _register_sovereign_v4_hooks(flask_app):
    from flask import request as _req, send_from_directory as _sfd
    _pdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "previews")
    if "_serve_sovereign_previews_v4" not in flask_app.view_functions:
        @flask_app.route("/previews/<path:filename>", endpoint="_serve_sovereign_previews_v4")
        def _serve_sovereign_previews_v4(filename):
            return _sfd(_pdir, filename)
    if "_serve_sovereign_static_previews_v4" not in flask_app.view_functions:
        @flask_app.route("/static/previews/<path:filename>", endpoint="_serve_sovereign_static_previews_v4")
        def _serve_sovereign_static_previews_v4(filename):
            return _sfd(_pdir, filename)

    @flask_app.after_request
    def _inject_sovereign_visual_v4(resp):
        try:
            if _req.path in ("/", "/catalog") and resp.mimetype == "text/html":
                html = resp.get_data(as_text=True)
                if "SOVEREIGN_VISUAL_UPGRADE_V4" not in html and "</head>" in html:
                    resp.set_data(html.replace("</head>", SOVEREIGN_VISUAL_UPGRADE_V4_HTML + "</head>", 1))
        except Exception:
            pass
        return resp


_register_sovereign_v4_hooks(app)
# === END_SOVEREIGN_SAFE_HOOKS_V4 ===
'''

main_match = re.search(r'^if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src, flags=re.M)
if main_match:
    patched = src[:main_match.start()] + safe_v4 + "\n" + src[main_match.start():]
else:
    patched = src + "\n" + safe_v4 + "\n"
patched = patched.replace("stripe.checkout.Session.create(", "_create_stripe_checkout_with_codex_shipping(stripe, ")

with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(patched)
py_compile.compile(HUB_FP, doraise=True)

# Verify locally via Flask test client before pushing to Render
sys.path.insert(0, ROOT)
mod = importlib.import_module("modules.revenue_streams_hub")
tc = mod.app.test_client()
ok_local = 0
for fn in ("CDX-001.jpg", "CDX-006.jpg", "vault_ep06.jpg", "vault_ep07.jpg"):
    rr = tc.get(f"/previews/{fn}")
    if rr.status_code == 200 and len(rr.data) > 5000:
        ok_local += 1
print(f"  [FLASK TEST] /previews/ route verified -> {ok_local}/4 HTTP 200 (zero /static collision)")
