import json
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
    print(f"[cloud_gateway] Hub import fallback active: {HUB_IMPORT_ERROR}", file=sys.stderr)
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
        cat = _load_catalog()
        streams = cat.get("streams") or []
        return jsonify({"status": "ok", "apex": "v5.1", "total_skus": len(streams), "streams": streams})

    @app.route("/api/streams/status")
    def _api_streams_status():
        cat = _load_catalog()
        streams = cat.get("streams") or []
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
        cat = _load_catalog()
        item = next((s for s in (cat.get("streams") or []) if str(s.get("sku") or "").lower() == sku), None)
        if not item:
            return jsonify({"error": f"SKU not found: {sku}"}), 404
        cents = int(item.get("price_cents") or int(round(float(item.get("price_usd") or item.get("price") or 49) * 100)))
        base = request.host_url.rstrip("/")
        sess_kwargs = {
            "mode": "payment",
            "line_items": [{"price_data": {"currency": "usd", "product_data": {"name": item.get("name") or sku}, "unit_amount": cents}, "quantity": qty}],
            "success_url": f"{base}/catalog?paid=1&sku={sku}",
            "cancel_url": f"{base}/catalog?canceled=1&sku={sku}",
        }
        if sku.startswith("cdx-"):
            sess_kwargs["shipping_address_collection"] = {"allowed_countries": ["US"]}
            sess_kwargs["shipping_options"] = [{"shipping_rate_data": {"type": "fixed_amount", "fixed_amount": {"amount": 579, "currency": "usd"}, "display_name": "US Standard Shipping"}}]
        sess = stripe.checkout.Session.create(**sess_kwargs)
        return jsonify({"url": sess.url, "id": sess.id})

_rules = {r.rule for r in app.url_map.iter_rules()}
if "/api/health" not in _rules:
    @app.route("/api/health")
    def _sovereign_render_health():
        return {"status": "ok", "service": "sovereigncore-gateway", "boot_mode": BOOT_MODE, "hub_error": HUB_IMPORT_ERROR}, 200
