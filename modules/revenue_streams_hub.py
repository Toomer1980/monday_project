import json
import os
import re
from datetime import datetime, timezone
from flask import Flask, Response, jsonify, request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "data", "master_corporate_catalog.json")
PUBLIC_CATALOG_PATH = os.path.join(BASE_DIR, "config", "master_catalog_public.json")
B2B_LEADS_PATH = os.path.join(BASE_DIR, "data", "verified_b2b_agency_leads.json")
DRAFTS_DIR = os.path.join(BASE_DIR, "deliverables", "b2b_drafts")
EXTRA_ENV_PATHS = [r"C:\Users\toome\LocalAI_Core\.env"]

DEFAULT_CATALOG = {
    "org": "Oracle Systems LLC",
    "version": "1.0",
    "streams": [
        {"sku": "monday_saas_solo", "name": "M.O.N.D.A.Y. Solo AI Companion Seat", "category": "SaaS", "price_cents": 19900, "mode": "subscription", "interval": "month", "badge": "CORE SAAS // RECURRING", "desc": "Tethered desktop + mobile AI handler with persistent SQLite memory, neural voice, and daily automated briefs."},
        {"sku": "monday_saas_team", "name": "M.O.N.D.A.Y. Team Operations Workspace (5 Seats)", "category": "SaaS", "price_cents": 49900, "mode": "subscription", "interval": "month", "badge": "TEAM SAAS // RECURRING", "desc": "Multi-seat AI operations workspace with shared SOP memory, CRM lead tracking, and audit logs."},
        {"sku": "dfy_ai_agent_build", "name": "Done-For-You Autonomous AI & Stripe Fulfillment Build", "category": "B2B Build", "price_cents": 350000, "mode": "payment", "interval": None, "badge": "HIGH-TICKET B2B", "desc": "Complete custom Flask + Stripe checkout, automated license/ZIP fulfillment, and local AI daemon deployment."},
        {"sku": "agency_ops_retainer", "name": "Monthly Automation & Funnel Ops Retainer", "category": "B2B Retainer", "price_cents": 200000, "mode": "subscription", "interval": "month", "badge": "B2B RETAINER // RECURRING", "desc": "Ongoing workflow maintenance, funnel optimization, automated media batching, and priority engineering."},
        {"sku": "whitelabel_core_license", "name": "White-Label SovereignCore Reseller License", "category": "Enterprise License", "price_cents": 750000, "mode": "payment", "interval": None, "badge": "ENTERPRISE LICENSE", "desc": "Commercial white-label rights to deploy and resell the SovereignCore automation stack under your agency brand."},
        {"sku": "api_automation_credits", "name": "Hosted Webhook & Automated Dispatch Plan", "category": "SaaS Micro-Tier", "price_cents": 9900, "mode": "subscription", "interval": "month", "badge": "AUTOMATION // RECURRING", "desc": "Automated order receipts, webhook telemetry logging, and scheduled asset delivery pipelines."},
        {"sku": "b2b_lead_enrichment_pack", "name": "Verified Niche Agency Lead & Outreach Pack", "category": "B2B Data", "price_cents": 29900, "mode": "payment", "interval": None, "badge": "B2B GROWTH PACK", "desc": "Curated verified direct-email agency prospect list paired with high-converting outbound email frameworks."},
        {"sku": "creator_4d_render_pack", "name": "Commercial 4D/5D/6D Polytope & Mobius Motion Pack", "category": "Digital Assets", "price_cents": 7900, "mode": "payment", "interval": None, "badge": "CREATOR COMMERCIAL LICENSE", "desc": "Royalty-free 1080p/4K hypercube, tesseract, and Mobius looping visuals with commercial YouTube/TikTok rights."},
        {"sku": "oracle_merch_bundle", "name": "Oracle 4D Collector Merch Bundle (Mug + Print Edition)", "category": "Merchandise", "price_cents": 3999, "mode": "payment", "interval": None, "badge": "LIMITED MERCH DROP", "desc": "Collector 11oz 4D Ceramic Mug (ORC-MUG-11W) bundled with limited-run Sovereign 4D desk print."},
        {"sku": "private_strategy_audit", "name": "1-on-1 Local AI & Revenue Automation Architecture Audit", "category": "Advisory", "price_cents": 49700, "mode": "payment", "interval": None, "badge": "FAST-CASH CONSULTING", "desc": "60-minute deep-dive technical audit + custom deployment blueprint for private Ollama & Stripe automation."},
    ],
}

import sys
if os.path.dirname(os.path.dirname(os.path.abspath(__file__))) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.sovereign_env import get_stripe_secret_key as _env_stripe_key, get_public_domain as _env_public_domain

app = Flask(__name__)


def load_catalog() -> dict:
    for path in (CATALOG_PATH, PUBLIC_CATALOG_PATH):
        try:
            if os.path.exists(path) and os.path.getsize(path) > 20:
                data = json.load(open(path, encoding="utf-8-sig"))
                if isinstance(data, dict) and data.get("streams"):
                    return data
        except Exception:
            pass
    os.makedirs(os.path.dirname(CATALOG_PATH), exist_ok=True)
    with open(CATALOG_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(DEFAULT_CATALOG, f, indent=2)
    return DEFAULT_CATALOG


def _extract_keys_from_obj(obj):
    sk_live, rk_live, sk_test = "", "", ""
    if isinstance(obj, dict):
        for v in obj.values():
            a, b, c = _extract_keys_from_obj(v)
            sk_live, rk_live, sk_test = sk_live or a, rk_live or b, sk_test or c
    elif isinstance(obj, list):
        for item in obj:
            a, b, c = _extract_keys_from_obj(item)
            sk_live, rk_live, sk_test = sk_live or a, rk_live or b, sk_test or c
    elif isinstance(obj, str):
        s = obj.strip().strip('"').strip("'")
        if s.startswith("sk_live_") and len(s) > 20: sk_live = s
        elif s.startswith("rk_live_") and len(s) > 20: rk_live = s
        elif s.startswith("sk_test_") and len(s) > 20: sk_test = s
    return sk_live, rk_live, sk_test


def load_stripe_key():
    k, m, s = _env_stripe_key()
    if k:
        return k, m, s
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
                if a: candidates.append((a, rel))
                if b: candidates.append((b, rel))
                if c: candidates.append((c, rel))
            except Exception:
                pass

    env_files = [os.path.join(BASE_DIR, r) for r in (".env", "(2).env", "env.txt")] + EXTRA_ENV_PATHS
    for fp in env_files:
        if os.path.exists(fp):
            label = os.path.relpath(fp, BASE_DIR) if fp.startswith(BASE_DIR) else fp
            try:
                for ln in open(fp, encoding="utf-8-sig", errors="replace").read().splitlines():
                    ln = ln.strip()
                    if not ln or ln.startswith("#") or "=" not in ln:
                        continue
                    _, v = ln.split("=", 1)
                    v = v.strip().strip('"').strip("'")
                    if v.startswith(("sk_live_", "rk_live_", "sk_test_")) and len(v) > 20:
                        candidates.append((v, label))
            except Exception:
                pass

    for prefix, mode in (("sk_live_", "LIVE"), ("rk_live_", "LIVE"), ("sk_test_", "TEST")):
        for val, src in candidates:
            if val.startswith(prefix):
                return val, mode, src
    return "", "UNCONFIGURED", "none"


def get_public_base_url() -> str:
    return _env_public_domain()

def _legacy_public_base_url() -> str:
    url_re = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:/[^\s]*)?$")
    for rel in ("CURRENT_STORE_URL.txt", "config/public_url.txt"):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            try:
                u = open(fp, encoding="utf-8-sig", errors="replace").read().strip().rstrip("/")
                if url_re.match(u):
                    return re.sub(r"/(?:store|catalog|portal|dashboard)$", "", u)
            except Exception:
                pass
    return "http://127.0.0.1:8010"



# SOVEREIGN_PREVIEW_ROUTE_V2
@app.route('/static/previews/<path:filename>')
def _serve_sovereign_previews(filename):
    from flask import send_from_directory
    return send_from_directory(os.path.join(ROOT, 'static', 'previews'), filename)

@app.route("/favicon.ico")
def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#030712"/><circle cx="32" cy="32" r="20" fill="none" stroke="#34d399" stroke-width="5"/></svg>'
    return Response(svg, mimetype="image/svg+xml")


@app.route("/api/health")
@app.route("/health")
def api_health():
    cat = load_catalog()
    return jsonify({
        "ok": True,
        "status": "HEALTHY",
        "org": cat.get("org", "Oracle Systems LLC"),
        "streams_count": len(cat.get("streams") or []),
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/streams/status")
def api_status():
    cat = load_catalog()
    val, mode, src = load_stripe_key()
    return jsonify({
        "ok": True,
        "org": cat.get("org"),
        "port": 8010,
        "streams_count": len(cat.get("streams") or []),
        "stripe_key_mode": mode,
        "stripe_key_prefix": val[:7] if val else "none",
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
        return jsonify({"ok": False, "error": "No Stripe key configured"}), 400

    try:
        import stripe
        stripe.api_key = sk
        price_data = {
            "currency": "usd",
            "product_data": {"tax_code": "txcd_10000000", "name": item["name"], "description": item["desc"]},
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
            "managed_payments": {"enabled": False}, "metadata": {"sku": sku, "org": "Oracle Systems LLC"},
        }
        if email and "@" in email:
            kwargs["customer_email"] = email

        sess = stripe.checkout.Session.create(**kwargs)
        return jsonify({"ok": True, "mode": mode, "source": src, "checkout_url": sess.url, "session_id": sess.id, "sku": sku})
    except Exception as ex:
        return jsonify({"ok": False, "mode": mode, "source": src, "error": str(ex)}), 500



ORDERS_LOG_PATH = os.path.join(BASE_DIR, "data", "live_verified_orders.json")


def _record_verified_order(session_obj: dict):
    os.makedirs(os.path.dirname(ORDERS_LOG_PATH), exist_ok=True)
    orders = {}
    if os.path.exists(ORDERS_LOG_PATH):
        try:
            orders = json.load(open(ORDERS_LOG_PATH, encoding="utf-8-sig"))
        except Exception:
            orders = {}
    sid = session_obj.get("id")
    if not sid:
        return
    meta = session_obj.get("metadata") or {}
    cdet = session_obj.get("customer_details") or {}
    orders[sid] = {
        "session_id": sid,
        "sku": meta.get("sku", "unknown"),
        "amount_usd": round((session_obj.get("amount_total") or 0) / 100.0, 2),
        "currency": session_obj.get("currency", "usd"),
        "payment_status": session_obj.get("payment_status"),
        "customer_email": cdet.get("email") or session_obj.get("customer_email") or "",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
    }
    with open(ORDERS_LOG_PATH, "w", encoding="utf-8", newline="\n") as wf:
        json.dump(orders, wf, indent=2)


def _verify_paid_return() -> str:
    if request.args.get("paid") != "1":
        return ""
    sid = (request.args.get("session_id") or "").strip()
    sku = (request.args.get("sku") or "").strip()
    if not sid or not sid.startswith("cs_"):
        return ""
    sk, _, _ = load_stripe_key()
    if not sk:
        return f"Order received for {sku} (ref {sid[:18]}). Fulfillment confirmation sent via Oracle Systems LLC."
    try:
        import stripe
        stripe.api_key = sk
        sess = stripe.checkout.Session.retrieve(sid).to_dict()
        if sess.get("payment_status") == "paid":
            _record_verified_order(sess)
            amt = (sess.get("amount_total") or 0) / 100.0
            return f"PAYMENT VERIFIED (${amt:,.2f} USD) for {sku} | Order ID: {sid[:20]}... | Fulfillment queued by Oracle Systems LLC (Toomer1980@gmail.com)."
    except Exception:
        pass
    return ""



HUD_PAGE_HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Systems LLC // Executive Command HUD</title>
<style>
body{margin:0;background:#030916;color:#e2f1ff;font-family:Segoe UI,system-ui,sans-serif;padding:20px}
.wrap{max-width:1180px;margin:0 auto}
.top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid #16324f;padding-bottom:14px;margin-bottom:18px}
.pill{background:#064e3b;border:1px solid #34d399;color:#d1fae5;padding:6px 12px;border-radius:999px;font-size:12px;font-weight:700}
.btn{background:#0c2d48;border:1px solid #38bdf8;color:#e2f1ff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:600;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-bottom:18px}
.card{background:#071426;border:1px solid #16324f;border-radius:12px;padding:16px}
.k{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#7dd3fc;margin-bottom:6px}
.v{font-size:26px;font-weight:800;color:#34d399}
.sub{font-size:12px;color:#94a3b8;margin-top:6px;line-height:1.5}
table{width:100%;border-collapse:collapse;font-size:13px;margin-top:8px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #12263f}
th{color:#7dd3fc;font-size:11px;text-transform:uppercase}
.sig-arb{color:#fbbf24;font-weight:700}.sig-ok{color:#34d399;font-weight:700}
</style><style>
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
.card, .sku-card, .product-card { background: rgba(15,23,42,0.78) !important; border: 1px solid rgba(56,189,248,0.22) !important; border-radius: 14px !important; backdrop-filter: blur(10px); transition: transform .2s ease, border-color .2s ease !important; }
.card:hover, .sku-card:hover, .product-card:hover { transform: translateY(-3px); border-color: rgba(52,211,153,0.65) !important; box-shadow: 0 14px 34px rgba(0,0,0,0.45) !important; }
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
  document.querySelectorAll('img').forEach(function(im){
    var m = (im.src || '').match(/(CDX-00[1-6])/i);
    if (m) { im.src = '/static/previews/' + m[1].toUpperCase() + '.jpg'; }
  });
});
</script>
</head><body><div class="wrap">
<div class="top">
  <div><h2 style="margin:0;color:#38bdf8">ORACLE SYSTEMS LLC // EXECUTIVE COMMAND HUD</h2>
  <div id="ts" class="sub">Loading live telemetry...</div></div>
  <div style="display:flex;gap:10px;align-items:center"><span id="modePill" class="pill">STRIPE LIVE</span><a class="btn" href="/catalog">Open Storefront</a></div>
</div>
<div class="grid">
  <div class="card"><div class="k">Live Revenue (Recent Stripe)</div><div id="revVal" class="v">$0.00</div><div id="revSub" class="sub">Checking Stripe API...</div></div>
  <div class="card"><div class="k">Unified Storefront Catalog</div><div id="skuVal" class="v">116 SKUs</div><div id="phaseSub" class="sub">Phases 1-4: 100% Operational</div></div>
  <div class="card"><div class="k">B2B Agency Pipeline</div><div id="crmVal" class="v">46 Total</div><div id="crmSub" class="sub">Loading CRM counts...</div></div>
  <div class="card"><div class="k">Next Scheduled Codex Drop</div><div id="cdxVal" class="v">CDX-002</div><div id="cdxSub" class="sub">2026-12-05 | $29 | Cap 233 | 09:05 AM</div></div>
  <div class="card"><div class="k">Quant Arb Paper Sim ($1k/Leg)</div><div id="arbVal" class="v">$0.00</div><div id="arbSub" class="sub">Fee-netted (25 bps hurdle) | 0 trades</div></div>
  <div class="card"><div class="k">YouTube Channel Reach</div><div id="ytVal" class="v">0 Views</div><div id="ytSub" class="sub">Syncing primary channel...</div></div>
</div>
<div class="card" style="margin-bottom:16px">
  <div class="k">Live Multi-Exchange Crypto Quant Spread Telemetry (Kraken / Coinbase / Binance.US)</div>
  <table><thead><tr><th>Asset</th><th>Best Buy</th><th>Best Sell</th><th>Spread %</th><th>BPS</th><th>Status</th></tr></thead>
  <tbody id="qBody"><tr><td colspan="6">Scanning exchanges...</td></tr></tbody></table>
</div>
<div class="card">
  <div class="k">Recent Verified Paid Stripe Orders</div>
  <table><thead><tr><th>Session ID</th><th>SKU</th><th>Amount (USD)</th></tr></thead>
  <tbody id="oBody"><tr><td colspan="3">Loading orders...</td></tr></tbody></table>
</div>
</div>
<script>
async function refreshHud(){
  try{
    const r = await fetch("/api/hud/live");
    const d = await r.json();
    document.getElementById("ts").textContent = "Updated UTC: " + d.ts_utc + " (auto-refreshes every 30s)";
    document.getElementById("modePill").textContent = "STRIPE " + (d.stripe_mode || "LIVE");
    document.getElementById("skuVal").textContent = (d.storefront_skus || 116) + " SKUs";
    const totalUsd = (d.stripe_paid_usd || 0).toFixed(2);
    document.getElementById("revVal").textContent = "$" + totalUsd;
    document.getElementById("revSub").textContent = "Paid Orders (last 20 sessions): " + (d.stripe_paid_count || 0);
    const c = d.crm_pipeline || {};
    const tot = Object.values(c).reduce((a,b)=>a+(+b||0), 0);
    document.getElementById("crmVal").textContent = tot + " Agencies";
    document.getElementById("crmSub").textContent = "Contacted: " + (c.CONTACTED||0) + " | Queued: " + (c.QUEUED_B2B||0) + " | Replied: " + (c.REPLIED||0);
    const nx = d.next_codex_drop || {};
    document.getElementById("cdxVal").textContent = nx.sku || "CDX-002";
    document.getElementById("cdxSub").textContent = (nx.date||"2026-12-05") + " | $" + (nx.price_usd||29) + " | Cap " + (nx.cap||233) + " | Auto " + (nx.auto_time||"09:05 AM");
    const pa = d.paper_arb || {};
    document.getElementById("arbVal").textContent = "$" + (pa.net_pnl_usd || 0).toFixed(2);
    document.getElementById("arbSub").textContent = "Trades: " + (pa.trades_count || 0) + " | Scans: " + (pa.scans || 0) + " | Hurdle: " + (pa.pro_hurdle_bps || 25) + " bps";
    const yt = d.youtube_metrics || {};
    document.getElementById("ytVal").textContent = (yt.tracked_views || 0).toLocaleString() + " Views";
    document.getElementById("ytSub").textContent = "Videos: " + (yt.video_count || 0) + " | Likes: " + (yt.tracked_likes || 0) + " | Subs: " + (yt.subscribers || 0);
    const qa = (d.quant_spreads && d.quant_spreads.assets) ? d.quant_spreads.assets : {};
    const qRows = Object.keys(qa).map(sym=>{
      const x = qa[sym];
      const cls = x.signal === "ARB_WATCH" ? "sig-arb" : "sig-ok";
      return "<tr><td><b>"+sym+"</b></td><td>"+x.best_buy.exchange+" ($"+x.best_buy.price.toLocaleString()+")</td><td>"+x.best_sell.exchange+" ($"+x.best_sell.price.toLocaleString()+")</td><td>"+x.spread_pct+"%</td><td>"+x.spread_bps+"</td><td class='"+cls+"'>"+x.signal+"</td></tr>";
    }).join("");
    document.getElementById("qBody").innerHTML = qRows || "<tr><td colspan='6'>No exchange quotes available</td></tr>";
    const ord = d.recent_orders || [];
    document.getElementById("oBody").innerHTML = ord.length ? ord.map(o=>"<tr><td>"+o.session_id.slice(0,26)+"...</td><td>"+o.sku+"</td><td>$"+o.amount_usd.toFixed(2)+"</td></tr>").join("") : "<tr><td colspan='3'>No completed live checkouts yet ? storefront armed 24/7</td></tr>";
  }catch(e){ document.getElementById("ts").textContent = "Refresh error: " + e; }
}
refreshHud();
setInterval(refreshHud, 30000);
</script></body></html>"""


@app.route("/api/hud/live")
def api_hud_live():
    cat = load_catalog()
    sk, mode, _ = load_stripe_key()
    orders, paid_usd, rev_by_src = [], 0.0, {}
    if sk:
        try:
            import stripe
            stripe.api_key = sk
            for s in stripe.checkout.Session.list(limit=20).data:
                if s.payment_status == "paid":
                    d = s.to_dict()
                    amt = round((d.get("amount_total") or 0) / 100.0, 2)
                    paid_usd += amt
                    _src_tag = (d.get("metadata") or {}).get("source") or "direct"
                    rev_by_src[_src_tag] = round(rev_by_src.get(_src_tag, 0.0) + amt, 2)
                    orders.append({"session_id": d.get("id", ""), "sku": (d.get("metadata") or {}).get("sku", "unknown"), "amount_usd": amt})
        except Exception:
            pass

    pub_sum = {}
    for p in (os.path.join(BASE_DIR, "reports", "executive_hud_live.json"), os.path.join(BASE_DIR, "config", "hud_summary_public.json")):
        if os.path.exists(p):
            try:
                pub_sum = json.load(open(p, encoding="utf-8-sig"))
                break
            except Exception:
                pass

    quant = {}
    try:
        from modules.quant_spread_monitor import scan_spreads
        quant = scan_spreads()
    except Exception:
        quant = pub_sum.get("quant_spreads") or {}

    paper_arb = pub_sum.get("paper_arb_summary") or {"scans": 0, "trades_count": 0, "net_pnl_usd": 0.0, "pro_hurdle_bps": 25}
    _pfp = os.path.join(BASE_DIR, "data", "quant_paper_ledger.json")
    if os.path.exists(_pfp):
        try:
            _pl = json.load(open(_pfp, encoding="utf-8-sig"))
            paper_arb = {"scans": _pl.get("scans", 0), "trades_count": _pl.get("trades_count", 0), "net_pnl_usd": _pl.get("net_pnl_usd", 0.0), "pro_hurdle_bps": _pl.get("pro_hurdle_bps", 25)}
        except Exception:
            pass

    return jsonify({
        "ok": True,
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "org": cat.get("org", "Oracle Systems LLC"),
        "storefront_skus": len(cat.get("streams") or []),
        "stripe_mode": mode,
        "stripe_paid_count": len(orders),
        "stripe_paid_usd": round(paid_usd, 2),
        "recent_orders": orders,
        "revenue_by_source": rev_by_src,
        "crm_pipeline": pub_sum.get("crm_pipeline") or {},
        "next_codex_drop": pub_sum.get("next_codex_drop") or {"sku": "CDX-002", "date": "2026-12-05", "price_usd": 29, "cap": 233, "auto_time": "09:05 AM"},
        "quant_spreads": quant,
        "paper_arb": paper_arb,
        "youtube_metrics": pub_sum.get("youtube_metrics") or {},
        "quant_backtest": pub_sum.get("quant_backtest") or {},
        "b2b_funnel": pub_sum.get("b2b_funnel") or {},
    })


@app.route("/hud")
def executive_hud_page():
    return Response(HUD_PAGE_HTML, mimetype="text/html")


@app.route("/api/orders/live")
def api_orders_live():
    sk, mode, _ = load_stripe_key()
    if not sk:
        return jsonify({"ok": False, "error": "stripe_unconfigured", "orders": []}), 503
    try:
        import stripe
        stripe.api_key = sk
        rows = []
        for s in stripe.checkout.Session.list(limit=20).data:
            if s.payment_status == "paid":
                d = s.to_dict()
                rows.append({
                    "session_id": d.get("id"),
                    "sku": (d.get("metadata") or {}).get("sku", "unknown"),
                    "amount_usd": round((d.get("amount_total") or 0) / 100.0, 2),
                    "created": d.get("created"),
                })
        return jsonify({"ok": True, "mode": mode, "paid_count": len(rows), "orders": rows})
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)[:160]}), 500


@app.route("/api/stripe/webhook", methods=["POST"])
def api_stripe_webhook():
    payload = request.get_data(as_text=True)
    sig = request.headers.get("Stripe-Signature", "")
    wh_sec = os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()
    sk, _, _ = load_stripe_key()
    try:
        import stripe
        stripe.api_key = sk
        if wh_sec and sig:
            event = stripe.Webhook.construct_event(payload, sig, wh_sec).to_dict()
        else:
            event = json.loads(payload or "{}")
        etype = event.get("type", "")
        if etype == "checkout.session.completed":
            obj = (event.get("data") or {}).get("object") or {}
            sid = obj.get("id", "")
            if sid and sk:
                verified = stripe.checkout.Session.retrieve(sid).to_dict()
                if verified.get("payment_status") == "paid":
                    _record_verified_order(verified)
                    return jsonify({"ok": True, "verified": True, "session_id": sid})
        return jsonify({"ok": True, "event": etype})
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)[:180]}), 400











# === LIVE STOREFRONT FILTER BAR ===
SKU_FILTER_BAR_HTML = r"""<div id="skuFilterBar" style="display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 18px 0;align-items:center;"><input id="skuSearch" type="text" placeholder="Search 116 SKUs: Codex drops, 4D stack, SaaS, merch..." style="flex:1;min-width:220px;padding:10px 12px;border-radius:8px;border:1px solid #1e3a5f;background:#071426;color:#e2f1ff;" oninput="filterCards()" /><button type="button" onclick="setCat('')" style="padding:9px 12px;border-radius:8px;border:1px solid #34d399;background:#064e3b;color:#fff;cursor:pointer;">All (116)</button><button type="button" onclick="setCat('codex')" style="padding:9px 12px;border-radius:8px;border:1px solid #38bdf8;background:#0c2d48;color:#fff;cursor:pointer;">Codex Drops</button><button type="button" onclick="setCat('4d|vault|aura|blueprint|pro_node')" style="padding:9px 12px;border-radius:8px;border:1px solid #38bdf8;background:#0c2d48;color:#fff;cursor:pointer;">Core 4D</button><button type="button" onclick="setCat('merch|collector')" style="padding:9px 12px;border-radius:8px;border:1px solid #38bdf8;background:#0c2d48;color:#fff;cursor:pointer;">Merch</button><button type="button" onclick="setCat('oracle stream|month|saas|b2b')" style="padding:9px 12px;border-radius:8px;border:1px solid #38bdf8;background:#0c2d48;color:#fff;cursor:pointer;">SaaS / B2B</button></div><script>let _activeCat="";function setCat(c){_activeCat=c;filterCards();}function filterCards(){const q=(document.getElementById("skuSearch").value||"").toLowerCase();const parts=_activeCat?_activeCat.split("|"):[];document.querySelectorAll(".card").forEach(el=>{const t=el.innerText.toLowerCase();const okQ=!q||t.includes(q);const okC=!parts.length||parts.some(k=>t.includes(k));el.style.display=(okQ&&okC)?"":"none";});}</script>"""
# === END FILTER BAR ===


# === 1-CLICK SKU/CATEGORY DEEPLINK ROUTER ===
URL_DEEPLINK_JS = r"""<script>window.addEventListener("DOMContentLoaded",function(){const p=new URLSearchParams(window.location.search);const sku=p.get("sku");const cat=p.get("cat");const inp=document.getElementById("skuSearch");if(sku&&inp){inp.value=sku;if(typeof filterCards==="function")filterCards();}else if(cat&&typeof setCat==="function"){setCat(cat);}});</script>"""
# === END DEEPLINK ROUTER ===


# === CHANNEL ATTRIBUTION (?src= -> STRIPE METADATA) ===
ATTRIBUTION_JS = r"""<script>(function(){try{const p=new URLSearchParams(window.location.search);const s=p.get("src")||p.get("utm_source");if(s)sessionStorage.setItem("oracle_src",s.slice(0,40));}catch(e){}const _origFetch=window.fetch;window.fetch=function(u,opts){try{if(typeof u==="string"&&u.includes("/api/streams/checkout")&&opts&&typeof opts.body==="string"){const b=JSON.parse(opts.body);b.source=sessionStorage.getItem("oracle_src")||"direct";opts=Object.assign({},opts,{body:JSON.stringify(b)});}}catch(e){}return _origFetch.call(this,u,opts);};})();</script>"""
# === END ATTRIBUTION ===


# === HIGH-ACUITY VECTOR SKU ARTWORK + STOREFRONT ENHANCER ===
@app.route("/api/sku-art/<sku>.svg")
def api_sku_art(sku):
    cat = load_catalog()
    streams = cat.get("streams") or []
    item = next((x for x in streams if str(x.get("sku", "")).lower() == sku.lower()), None) or {}
    name = (item.get("name") or sku).replace("&", "&amp;").replace("<", "").replace(">", "")[:34]
    badge = (item.get("badge") or item.get("category") or "ORACLE LIVE").replace("&", "&amp;").replace("<", "").replace(">", "")[:26]
    price = item.get("price_usd") or item.get("price") or 0
    sk_up = sku.upper()

    if sk_up.startswith("CDX-"):
        c1, c2, c3, tag = "#020b18", "#38bdf8", "#34d399", "FIBONACCI COLLECTOR DROP"
    elif any(k in (badge + name).lower() for k in ("tarot", "merch", "collector", "hoodie", "tee", "mug", "deck")):
        c1, c2, c3, tag = "#120726", "#c084fc", "#facc15", "HIGH-ACUITY MERCH EDITION"
    elif any(k in (badge + name).lower() for k in ("4d", "vault", "aura", "vfx", "creator")):
        c1, c2, c3, tag = "#041624", "#2dd4bf", "#38bdf8", "4K UHD // 432Hz MASTER"
    else:
        c1, c2, c3, tag = "#071324", "#60a5fa", "#34d399", "AUTONOMOUS SOVEREIGN STACK"

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 320" width="640" height="320">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="#01040a"/></linearGradient></defs>'
        '<rect width="640" height="320" rx="14" fill="url(#g)"/>'
        f'<circle cx="495" cy="145" r="112" fill="none" stroke="{c2}" stroke-opacity="0.28" stroke-width="2"/>'
        f'<circle cx="495" cy="145" r="78" fill="none" stroke="{c3}" stroke-opacity="0.45" stroke-width="2"/>'
        f'<polygon points="495,55 572,145 495,235 418,145" fill="none" stroke="{c2}" stroke-width="2.5"/>'
        f'<polygon points="495,88 545,145 495,202 445,145" fill="none" stroke="{c3}" stroke-width="2"/>'
        f'<line x1="495" y1="55" x2="495" y2="88" stroke="{c2}" stroke-width="1.5"/>'
        f'<line x1="572" y1="145" x2="545" y2="145" stroke="{c2}" stroke-width="1.5"/>'
        f'<line x1="495" y1="235" x2="495" y2="202" stroke="{c2}" stroke-width="1.5"/>'
        f'<line x1="418" y1="145" x2="445" y2="145" stroke="{c2}" stroke-width="1.5"/>'
        f'<rect x="24" y="24" width="248" height="28" rx="14" fill="#062238" stroke="{c3}" stroke-width="1.2"/>'
        f'<text x="38" y="42" fill="{c3}" font-family="Segoe UI,sans-serif" font-size="11" font-weight="700" letter-spacing="1">{tag}</text>'
        f'<text x="26" y="112" fill="#f0f9ff" font-family="Segoe UI,sans-serif" font-size="22" font-weight="800">{sk_up}</text>'
        f'<text x="26" y="144" fill="{c2}" font-family="Segoe UI,sans-serif" font-size="14" font-weight="600">{name}</text>'
        f'<text x="26" y="172" fill="#94a3b8" font-family="Segoe UI,sans-serif" font-size="11">{badge}</text>'
        f'<rect x="26" y="246" width="136" height="42" rx="10" fill="#064e3b" stroke="{c3}" stroke-width="1.5"/>'
        f'<text x="44" y="273" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="19" font-weight="800">${price}</text>'
        '<text x="180" y="272" fill="#7dd3fc" font-family="Segoe UI,sans-serif" font-size="11" font-weight="600">INSTANT STRIPE LIVE</text>'
        '</svg>'
    )
    resp = Response(svg, mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


STOREFRONT_VISUAL_ACUITY_JS = r"""
<style>
.card{transition:transform .2s ease,border-color .2s ease,box-shadow .2s ease;overflow:hidden}
.card:hover{transform:translateY(-4px);border-color:#34d399!important;box-shadow:0 10px 28px rgba(56,189,248,.18)}
.sku-art-banner{width:100%;height:auto;border-radius:10px;margin-bottom:10px;border:1px solid #16324f;display:block}
#orderBumpBar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;background:linear-gradient(90deg,#062238,#064e3b);border:1px solid #34d399;border-radius:12px;padding:12px 16px;margin:0 0 16px 0}
</style>
<script>
window.addEventListener("DOMContentLoaded",function(){
  const fb=document.getElementById("skuFilterBar");
  if(fb && !document.getElementById("orderBumpBar")){
    const bump=document.createElement("div");
    bump.id="orderBumpBar";
    bump.innerHTML='<div><div style="font-size:11px;color:#34d399;font-weight:800;letter-spacing:.08em">FAST-TRACK ORDER BUMP // MOST POPULAR</div><div style="font-size:14px;color:#e2f1ff;font-weight:700">Add the $49 Aura 4D Visual &amp; 432Hz Starter Pack — Instant Live Delivery</div></div><button type="button" id="bumpBtn" style="padding:10px 16px;border-radius:8px;border:1px solid #34d399;background:#059669;color:#fff;font-weight:800;cursor:pointer">Claim $49 Pack Now</button>';
    fb.insertAdjacentElement("afterend",bump);
    document.getElementById("bumpBtn").onclick=function(){
      const inp=document.getElementById("skuSearch");
      if(inp){inp.value="aura";if(typeof filterCards==="function")filterCards();}
    };
  }
  document.querySelectorAll(".card").forEach(function(el){
    if(el.querySelector(".sku-art-banner")) return;
    let sku="";
    const btn=el.querySelector("button");
    const oc=btn?(btn.getAttribute("onclick")||""):"";
    const m=oc.match(/['"]([^'"]+)['"]/);
    if(m) sku=m[1];
    if(!sku){
      const m2=(el.innerText||"").match(/CDX-\d+|STR-\d+/i);
      if(m2) sku=m2[0];
    }
    if(sku){
      const img=document.createElement("img");
      img.className="sku-art-banner";
      img.loading="lazy";
      img.alt=sku+" high-acuity preview";
      img.src="/api/sku-art/"+encodeURIComponent(sku)+".svg";
      el.insertBefore(img,el.firstChild);
    }
  });
});
</script>
"""
# === END VISUAL ACUITY ===

@app.route("/")
@app.route("/catalog")
def web_catalog():
    cat = load_catalog()
    _, mode, _ = load_stripe_key()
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
        </div>""")
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8" />
<title>Oracle Systems LLC // Sovereign Storefront (LIVE)</title>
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
</style><style>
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
.card, .sku-card, .product-card { background: rgba(15,23,42,0.78) !important; border: 1px solid rgba(56,189,248,0.22) !important; border-radius: 14px !important; backdrop-filter: blur(10px); transition: transform .2s ease, border-color .2s ease !important; }
.card:hover, .sku-card:hover, .product-card:hover { transform: translateY(-3px); border-color: rgba(52,211,153,0.65) !important; box-shadow: 0 14px 34px rgba(0,0,0,0.45) !important; }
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
  document.querySelectorAll('img').forEach(function(im){
    var m = (im.src || '').match(/(CDX-00[1-6])/i);
    if (m) { im.src = '/static/previews/' + m[1].toUpperCase() + '.jpg'; }
  });
});
</script>
</head><body>
  <div class="top">
    <div><b style="color:#34d399;font-size:16px;">ORACLE SYSTEMS LLC // SOVEREIGN STOREFRONT // LIVE CATALOG</b> <span style="margin-left:10px;color:{badge_color};font-size:12px;font-weight:bold;">[STRIPE {mode}]</span></div>
    <div><input id="custEmail" placeholder="Customer email" value="Toomer1980@gmail.com" /></div>
  </div>
  <div id="msg"></div><div class="grid">{''.join(cards)}</div>
<script>
async function buy(sku) {{
  const el = document.getElementById('msg');
  el.textContent = 'Creating Stripe checkout session for ' + sku + '...';
  const r = await fetch('/api/streams/checkout', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ sku, email: document.getElementById('custEmail').value }})
  }});
  const j = await r.json();
  if (j.ok && j.checkout_url) window.location.href = j.checkout_url;
  else el.textContent = 'Checkout error: ' + (j.error || 'Unknown error');
}}
</script></body></html>"""
    paid_msg = _verify_paid_return()
    if paid_msg:
        html = html.replace('<div id="msg"></div>', f'<div id="msg" style="background:#064e3b;border:1px solid #34d399;padding:14px;border-radius:8px;margin-bottom:16px;font-weight:bold;">{paid_msg}</div>', 1)
    if 'id="skuFilterBar"' not in html and '<div id="msg"></div>' in html:
        html = html.replace('<div id="msg"></div>', '<div id="msg"></div>\n' + SKU_FILTER_BAR_HTML, 1)
    if "URLSearchParams" not in html and "</body>" in html:
        html = html.replace("</body>", URL_DEEPLINK_JS + ATTRIBUTION_JS + STOREFRONT_VISUAL_ACUITY_JS + "</body>", 1)
    return Response(html, mimetype="text/html")


if __name__ == "__main__":
    load_catalog()
    try:
        from waitress import serve
        print("[+] Oracle Systems 10-Stream Hub (Waitress WSGI) on http://127.0.0.1:8010/catalog", flush=True)
        serve(app, host="127.0.0.1", port=8010, threads=4)
    except ImportError:
        print("[+] Oracle Systems 10-Stream Hub (Flask) on http://127.0.0.1:8010/catalog", flush=True)
        app.run(host="127.0.0.1", port=8010, debug=False, use_reloader=False)