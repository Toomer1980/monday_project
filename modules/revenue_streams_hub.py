import json
import os
import re
from datetime import datetime, timezone
from flask import Flask, Response, jsonify, request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "data", "revenue_streams_10_catalog.json")
B2B_LEADS_PATH = os.path.join(BASE_DIR, "data", "verified_b2b_agency_leads.json")
DRAFTS_DIR = os.path.join(BASE_DIR, "deliverables", "b2b_drafts")
EXTRA_ENV_PATHS = [r"C:\Users\toome\LocalAI_Core\.env"]

# Stripe Managed Payments eligible tax code (Electronically Supplied Services)
DEFAULT_TAX_CODE = "txcd_10000000"

app = Flask(__name__)


def _extract_keys_from_obj(obj):
    sk_live, rk_live, sk_test = "", "", ""
    if isinstance(obj, dict):
        for v in obj.values():
            a, b, c = _extract_keys_from_obj(v)
            sk_live = sk_live or a
            rk_live = rk_live or b
            sk_test = sk_test or c
    elif isinstance(obj, list):
        for item in obj:
            a, b, c = _extract_keys_from_obj(item)
            sk_live = sk_live or a
            rk_live = rk_live or b
            sk_test = sk_test or c
    elif isinstance(obj, str):
        s = obj.strip().strip('"').strip("'")
        if s.startswith("sk_live_") and len(s) > 20:
            sk_live = s
        elif s.startswith("rk_live_") and len(s) > 20:
            rk_live = s
        elif s.startswith("sk_test_") and len(s) > 20:
            sk_test = s
    return sk_live, rk_live, sk_test


def load_stripe_key():
    # Priority: sk_live_ -> rk_live_ -> sk_test_
    candidates = []
    for k in ("STRIPE_SECRET_KEY", "STRIPE_API_KEY", "STRIPE_LIVE_KEY", "STRIPE_LIVE_SECRET_KEY"):
        v = os.environ.get(k, "").strip()
        if v.startswith(("sk_live_", "rk_live_", "sk_test_")) and len(v) > 20:
            candidates.append((v, f"env:{k}"))

    for rel in (".stripe_env.json", "config/stripe_env.json", "config/stripe.json"):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            try:
                obj = json.load(open(fp, encoding="utf-8-sig", errors="replace"))
                a, b, c = _extract_keys_from_obj(obj)
                if a:
                    candidates.append((a, rel))
                if b:
                    candidates.append((b, rel))
                if c:
                    candidates.append((c, rel))
            except Exception:
                pass

    env_files = [os.path.join(BASE_DIR, r) for r in (".env", "(2).env", "env.txt")] + EXTRA_ENV_PATHS
    for fp in env_files:
        if os.path.exists(fp):
            label = os.path.relpath(fp, BASE_DIR) if fp.startswith(BASE_DIR) else fp
            for ln in open(fp, encoding="utf-8-sig", errors="replace").read().splitlines():
                ln = ln.strip()
                if not ln or ln.startswith("#") or "=" not in ln:
                    continue
                _, v = ln.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if v.startswith(("sk_live_", "rk_live_", "sk_test_")) and len(v) > 20:
                    candidates.append((v, label))

    for prefix, mode in (("sk_live_", "LIVE"), ("rk_live_", "LIVE"), ("sk_test_", "TEST")):
        for val, src in candidates:
            if val.startswith(prefix):
                return val, mode, src
    return "", "UNCONFIGURED", "none"


def get_public_base_url() -> str:
    url_re = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:/[^\s]*)?$")
    for rel in ("CURRENT_STORE_URL.txt", "config/public_url.txt"):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            u = open(fp, encoding="utf-8-sig", errors="replace").read().strip().rstrip("/")
            if url_re.match(u):
                return re.sub(r"/(?:store|catalog|portal|dashboard)$", "", u)
    return "http://127.0.0.1:8010"


def load_catalog() -> dict:
    return json.load(open(CATALOG_PATH, encoding="utf-8-sig"))


@app.route("/favicon.ico")
def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#030712"/><circle cx="32" cy="32" r="20" fill="none" stroke="#34d399" stroke-width="5"/></svg>'
    return Response(svg, mimetype="image/svg+xml")


@app.route("/api/streams/status")
def api_status():
    cat = load_catalog()
    val, mode, src = load_stripe_key()
    key_prefix = val[:7] if val else "none"
    return jsonify({
        "org": cat.get("org"),
        "version": "3.1",
        "port": 8010,
        "streams_count": len(cat.get("streams") or []),
        "stripe_key_mode": mode,
        "stripe_key_prefix": key_prefix,
        "stripe_key_source": src,
        "public_url": get_public_base_url(),
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/streams/list")
def api_list():
    return jsonify(load_catalog())


@app.route("/api/streams/checkout", methods=["POST"])
def api_checkout():
    data = request.get_json(silent=True) or {}
    sku = (data.get("sku") or "").strip()
    email = (data.get("email") or "").strip()
    cat = load_catalog()
    item = next((s for s in cat.get("streams", []) if s["sku"] == sku), None)
    if not item:
        return jsonify({"ok": False, "error": f"Unknown SKU: {sku}"}), 404

    sk, mode, src = load_stripe_key()
    if not sk:
        return jsonify({"ok": False, "error": "No Stripe key found"}), 400

    try:
        import stripe
        stripe.api_key = sk
        tax_code = item.get("tax_code") or DEFAULT_TAX_CODE
        price_data = {
            "currency": "usd",
            "product_data": {
                "name": item["name"],
                "description": item["desc"],
                "tax_code": tax_code,
            },
            "unit_amount": int(item["price_cents"]),
        }
        if item.get("mode") == "subscription" and item.get("interval"):
            price_data["recurring"] = {"interval": item["interval"]}

        base_url = get_public_base_url()
        kwargs = {
            "line_items": [{"price_data": price_data, "quantity": 1}],
            "mode": item.get("mode", "payment"),
            "success_url": f"{base_url}/catalog?paid=1&sku={sku}&session_id={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{base_url}/catalog?canceled=1&sku={sku}",
            "metadata": {"sku": sku, "org": "Oracle Systems LLC"},
        }
        if email and "@" in email:
            kwargs["customer_email"] = email

        try:
            sess = stripe.checkout.Session.create(**kwargs)
        except Exception as first_err:
            # Fallback if a specific SKU/category is ineligible for Stripe Managed Payments
            if "managed_payments" in str(first_err).lower() or "tax_code" in str(first_err).lower():
                kwargs["managed_payments"] = {"enabled": False}
                sess = stripe.checkout.Session.create(**kwargs)
            else:
                raise

        return jsonify({
            "ok": True,
            "mode": mode,
            "source": src,
            "tax_code": tax_code,
            "checkout_url": sess.url,
            "session_id": sess.id,
            "sku": sku,
        })
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 500


@app.route("/api/streams/generate-b2b-drafts", methods=["POST"])
def api_b2b_drafts():
    if not os.path.exists(B2B_LEADS_PATH):
        return jsonify({"ok": False, "error": "data/verified_b2b_agency_leads.json not found"}), 404
    os.makedirs(DRAFTS_DIR, exist_ok=True)
    b2b = json.load(open(B2B_LEADS_PATH, encoding="utf-8-sig", errors="replace"))
    leads = b2b.get("direct_email_leads") or []
    created = []
    pub = get_public_base_url()
    outreach_url = pub if "127.0.0.1" not in pub else "https://oraclesystemsllc.com"
    for idx, lead in enumerate(leads[:10], 1):
        agency = lead.get("agency") or lead.get("name") or lead.get("company") or f"Agency_{idx:02d}"
        email = lead.get("email") or lead.get("direct_email") or ""
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(agency))[:40]
        fp = os.path.join(DRAFTS_DIR, f"draft_{idx:02d}_{safe}.txt")
        body = (
            f"TO: {email}\n"
            f"SUBJECT: Automated AI & Turnkey Stripe Fulfillment for {agency}\n\n"
            f"Hi {agency} team,\n\n"
            "I'm Thomas Toomer, founder of Oracle Systems LLC. We build private, locally-hosted AI operations "
            "companions (M.O.N.D.A.Y.) and turnkey automated Stripe checkout-to-fulfillment pipelines for agencies.\n\n"
            "We have three immediate deployment options:\n"
            "- M.O.N.D.A.Y. Team Operations Workspace ($499/mo)\n"
            "- Done-For-You Autonomous AI & Stripe Fulfillment Build ($3,500)\n"
            "- White-Label SovereignCore Agency Reseller License ($7,500)\n\n"
            f"Catalog & details: {outreach_url}/catalog\n\n"
            "Open to a 10-minute walkthrough this week?\n\n"
            "Best,\nThomas Toomer II\nOracle Systems LLC\nToomer1980@gmail.com\n"
        )
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
        created.append({"agency": agency, "email": email, "file": os.path.relpath(fp, BASE_DIR)})
    return jsonify({"ok": True, "drafts_created": len(created), "outreach_url": outreach_url, "files": created})


@app.route("/")
@app.route("/catalog")
def web_catalog():
    cat = load_catalog()
    _, mode, _ = load_stripe_key()
    stripe_badge = f"STRIPE {mode}"
    badge_color = "#34d399" if mode == "LIVE" else ("#f59e0b" if mode == "TEST" else "#f87171")
    cards = []
    for s in cat.get("streams", []):
        amt = s["price_cents"] / 100.0
        suffix = f"/{s['interval']}" if s.get("interval") else " one-time"
        cards.append(f"""
        <div class="card">
          <div class="badge">{s['badge']}</div>
          <h3>{s['name']}</h3>
          <div class="price">${amt:,.2f}<span>{suffix}</span></div>
          <p>{s['desc']}</p>
          <button onclick="buy('{s['sku']}')">Launch Stripe Checkout</button>
        </div>
        """)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Oracle Systems LLC // 10-Stream SaaS & Revenue Hub</title>
<style>
  body {{ background:#030712; color:#e2f1ff; font-family:Consolas,'Segoe UI',sans-serif; margin:0; padding:28px; }}
  .top {{ max-width:1180px; margin:0 auto 24px; display:flex; justify-content:space-between; align-items:center; background:#0b1324; border:1px solid #1e3a5f; padding:16px 22px; border-radius:12px; flex-wrap:wrap; gap:12px; }}
  .grid {{ max-width:1180px; margin:0 auto; display:grid; grid-template-columns:repeat(auto-fit,minmax(310px,1fr)); gap:16px; }}
  .card {{ background:#0c1628; border:1px solid #1e3a5f; border-radius:12px; padding:20px; display:flex; flex-direction:column; gap:10px; }}
  .badge {{ color:#34d399; font-size:11px; font-weight:bold; letter-spacing:1px; }}
  .price {{ font-size:26px; color:#38bdf8; font-weight:bold; }}
  .price span {{ font-size:13px; color:#94a3b8; font-weight:normal; }}
  p {{ color:#94a3b8; font-size:13px; line-height:1.5; flex:1; }}
  button {{ background:#059669; color:#fff; border:none; border-radius:8px; padding:11px 14px; font-weight:bold; cursor:pointer; font-family:inherit; }}
  button:hover {{ background:#10b981; }}
  input {{ background:#061020; border:1px solid #38bdf8; color:#fff; padding:9px 12px; border-radius:8px; width:260px; font-family:inherit; }}
  #msg {{ max-width:1180px; margin:0 auto 14px; color:#34d399; font-size:13px; }}
</style>
</head>
<body>
  <div class="top">
    <div><b style="color:#34d399;font-size:16px;">ORACLE SYSTEMS LLC // 10-STREAM REVENUE HUB v3.1</b> <span style="margin-left:10px;color:{badge_color};font-size:12px;font-weight:bold;">[{stripe_badge}]</span></div>
    <div>
      <input id="custEmail" placeholder="Customer email (optional)" value="Toomer1980@gmail.com" />
      <button style="background:#0284c7;margin-left:8px;" onclick="genDrafts()">Generate 10 B2B Drafts</button>
    </div>
  </div>
  <div id="msg"></div>
  <div class="grid">{''.join(cards)}</div>
<script>
async function buy(sku) {{
  const el = document.getElementById('msg');
  el.textContent = 'Creating real Stripe checkout session for ' + sku + '...';
  const r = await fetch('/api/streams/checkout', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ sku, email: document.getElementById('custEmail').value }})
  }});
  const j = await r.json();
  if (j.ok && j.checkout_url) {{
    window.location.href = j.checkout_url;
  }} else {{
    el.textContent = 'Checkout error: ' + (j.error || 'Unknown error');
  }}
}}
async function genDrafts() {{
  const el = document.getElementById('msg');
  el.textContent = 'Generating B2B outreach drafts from verified_b2b_agency_leads.json...';
  const r = await fetch('/api/streams/generate-b2b-drafts', {{ method: 'POST' }});
  const j = await r.json();
  el.textContent = j.ok ? ('Created ' + j.drafts_created + ' B2B drafts -> ' + j.outreach_url + '/catalog') : ('Error: ' + j.error);
}}
</script>
</body>
</html>"""
    return Response(html, mimetype="text/html")


if __name__ == "__main__":
    print("[+] Oracle Systems 10-Stream Revenue Hub v3.1 starting on http://127.0.0.1:8010/catalog")
    app.run(host="127.0.0.1", port=8010, debug=False)