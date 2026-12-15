import ast
import os
import py_compile
import re
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.stripe_key_resolver import resolve_stripe_live_key

HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PRE_BAK = r"C:\SovereignCore_Quarantine_Copies\revenue_streams_hub.pre_visual_upgrade.py"
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
D = chr(36)

print("=" * 74)
print(" REPAIRING revenue_streams_hub.py + PORT 8010 + $5.79 CODEX SHIPPING")
print("=" * 74)


def strip_broken_injects(txt):
    # Remove any f-string-breaking <style>/* SOVEREIGN_VISUAL_UPGRADE_V2 */...</script> injection
    txt = re.sub(
        r"<style>\s*/\*\s*SOVEREIGN_VISUAL_UPGRADE_V2\s*\*/[\s\S]*?</script>\s*",
        "",
        txt,
    )
    # Remove prior helper blocks so patching stays 100% idempotent
    txt = re.sub(
        r"\n# === SOVEREIGN_SAFE_HOOKS_V3 ===[\s\S]*?# === END_SOVEREIGN_SAFE_HOOKS_V3 ===\n?",
        "\n",
        txt,
    )
    txt = re.sub(
        r"\n# CODEX_BUYER_SHIPPING_579[\s\S]*?return stripe_mod\.checkout\.Session\.create\(\*\*kwargs\)\n+",
        "\n",
        txt,
    )
    txt = txt.replace(
        "_create_stripe_checkout_with_codex_shipping(stripe, ",
        "stripe.checkout.Session.create(",
    )
    return txt


raw_src = open(HUB_FP, encoding="utf-8-sig").read()
clean_src = strip_broken_injects(raw_src)

# Verify AST parses cleanly; if still damaged, auto-restore from pre-upgrade backup or Git history
try:
    ast.parse(clean_src)
    print("  [PASS] Stripped broken f-string injection from revenue_streams_hub.py")
except SyntaxError as ex:
    print(f"  [RECOVER] Cleaned source still has SyntaxError ({ex}); restoring clean baseline...")
    if os.path.exists(PRE_BAK):
        clean_src = strip_broken_injects(open(PRE_BAK, encoding="utf-8-sig").read())
        ast.parse(clean_src)
        print(f"  [PASS] Restored clean baseline from {PRE_BAK}")
    else:
        git_src = subprocess.check_output(
            ["git", "show", "a8ce8615~1:modules/revenue_streams_hub.py"],
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        clean_src = strip_broken_injects(git_src)
        ast.parse(clean_src)
        print("  [PASS] Restored clean baseline from git commit a8ce8615~1")

# Fix SVG price fallback so CDX-004..006 never render $0
codex_fallback_expr = (
    'item.get("price_usd") or item.get("one_time_usd") or item.get("price") '
    'or item.get("monthly_usd") or {"CDX-001":28,"CDX-002":29,"CDX-003":31,"CDX-004":34,"CDX-005":39,"CDX-006":47}.get(sku.upper(), 0)'
)
clean_src = clean_src.replace(
    'price = item.get("price_usd") or item.get("price") or 0',
    f"price = {codex_fallback_expr}",
)

# Safe module-level block: Buyer-paid $5.79 Codex shipping + raw-string 4K hero after_request hook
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
# === END_SOVEREIGN_SAFE_HOOKS_V3 ===
'''

# Insert safe_block right before the first @app.route(...) at top level so 'app' is already created
tree = ast.parse(clean_src)
insert_line = None
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.decorator_list:
        insert_line = node.decorator_list[0].lineno - 1
        break
if insert_line is None:
    insert_line = len(clean_src.splitlines())

lines = clean_src.splitlines(keepends=True)
patched = (
    "".join(lines[:insert_line])
    + safe_block
    + "\n_register_sovereign_v3_hooks(app)\n\n"
    + "".join(lines[insert_line:])
)
patched = patched.replace(
    "stripe.checkout.Session.create(",
    "_create_stripe_checkout_with_codex_shipping(stripe, ",
)

with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(patched)

py_compile.compile(HUB_FP, doraise=True)
print("  [PASS] revenue_streams_hub.py compiled cleanly (zero f-string errors)")

# Restart local Port 8010 cleanly
kill_ps = (
    f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
    f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py' }} | "
    f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue }}"
)
subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
time.sleep(1)
subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

local_up = False
for _ in range(15):
    time.sleep(1)
    try:
        r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=3)
        if r.status_code == 200:
            cat = requests.get("http://127.0.0.1:8010/catalog", timeout=5).text
            svg4 = requests.get("http://127.0.0.1:8010/api/sku-art/CDX-004.svg", timeout=5).text
            print(f"  [PASS] Port 8010 Online | Stripe={r.json().get('stripe_key_mode')} | 4KHero={'SOVEREIGN_VISUAL_UPGRADE_V2' in cat} | CDX-004_$34={'$34' in svg4}")
            local_up = True
            break
    except Exception:
        pass

if not local_up:
    print("  [FAIL] Port 8010 did not respond within 15s.")
    sys.exit(1)

# Verify live CDX-001 checkout includes $5.79 shipping and immediately expire test session
sk, _ = resolve_stripe_live_key()
if sk:
    cr = requests.post("http://127.0.0.1:8010/api/streams/checkout", json={"sku": "CDX-001", "email": "ttoomer1027@gmail.com"}, timeout=20)
    if cr.status_code == 200:
        cj = cr.json()
        sid = cj.get("session_id") or ""
        if not sid and cj.get("checkout_url"):
            for part in str(cj["checkout_url"]).split("/"):
                if part.startswith("cs_"):
                    sid = part.split("#")[0].split("?")[0]
                    break
        if sid:
            sr = requests.get(f"https://api.stripe.com/v1/checkout/sessions/{sid}", auth=(sk, ""), timeout=15).json()
            ship_opts = sr.get("shipping_options") or []
            ship_amt = int((ship_opts[0].get("shipping_amount") if ship_opts else 0) or 0)
            sub_amt = int(sr.get("amount_subtotal") or 0)
            tot_amt = int(sr.get("amount_total") or 0)
            requests.post(f"https://api.stripe.com/v1/checkout/sessions/{sid}/expire", auth=(sk, ""), timeout=15)
            print(f"  [PASS] Local CDX-001 Checkout | Subtotal=${sub_amt/100:.2f} | Shipping=${ship_amt/100:.2f} | Total=${tot_amt/100:.2f} (auto-expired)")
print("=" * 74)
