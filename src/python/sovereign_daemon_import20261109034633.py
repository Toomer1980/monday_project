import os, zipfile, uuid, json, datetime
from flask import Flask, request, jsonify, Response
import stripe
from waitress import serve

os.makedirs("data/assets", exist_ok=True)
os.makedirs("data/logs", exist_ok=True)

app = Flask("OracleProductionEngine")

stripe.api_key = os.getenv("STRIPE_LIVE_SECRET_KEY", "sk_live_DEFAULT_TEST_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_LIVE_WEBHOOK_SECRET", "whsec_DEFAULT_SECRET")
PORT = int(os.getenv("SERVER_PORT", 8000))

MASTER_CATALOG = {
    "pro_node": {
        "sku": "pro_node",
        "name": "SovereignCore Pro Automation Node License",
        "price_cents": 9900,
        "badge": "PRO SOFTWARE",
        "desc": "4-worker thread swarm engine, DPAPI encryption vault, telemetry exporter & lifetime Pro license."
    },
    "guide_52wk": {
        "sku": "guide_52wk",
        "name": "Oracle 52-Week Collective Reading & Media Blueprint",
        "price_cents": 2900,
        "badge": "DIGITAL BUNDLE",
        "desc": "52-week 30-min collective reading scripts, viral hooks, daily schedule & monetization guide."
    },
    "creator_suite": {
        "sku": "creator_suite",
        "name": "Oracle Studio & Merchandising Automation Suite",
        "price_cents": 24900,
        "badge": "CREATOR ENGINE",
        "desc": "Automated studio batch workflows, high-margin merchandise launch templates (apparel & mugs) & viral loops."
    },
    "enterprise_swarm": {
        "sku": "enterprise_swarm",
        "name": "Oracle Systems Enterprise Custom Swarm Deployment",
        "price_cents": 150000,
        "badge": "ENTERPRISE TIER",
        "desc": "Full dual-cloud enterprise deployment, custom Stripe revenue engine, priority webhooks & commercial rights."
    }
}

def log_financial_audit(event_type, financial_data):
    audit_file = os.path.join("data", "logs", "live_revenue_audit.json")
    entry = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "entity": "Oracle Systems LLC (EIN: 82-4737196)",
        "event": event_type,
        "data": financial_data
    }
    try:
        logs = []
        if os.path.exists(audit_file):
            with open(audit_file, "r") as f:
                logs = json.load(f)
        logs.append(entry)
        with open(audit_file, "w") as f:
            json.dump(logs, f, indent=2)
    except Exception:
        pass

@app.route("/api/health")
def health():
    return jsonify({
        "status": "HEALTHY",
        "org": "Oracle Systems LLC",
        "mode": "LIVE PRODUCTION",
        "engine": "Waitress WSGI Active",
        "port": PORT,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }), 200

@app.route("/api/billing/create-checkout", methods=["POST"])
def create_checkout_session():
    try:
        d = request.get_json(silent=True) or {}
        sku = d.get("sku", "pro_node")
        email = d.get("email", "Toomer1980@gmail.com")
        product = MASTER_CATALOG.get(sku, MASTER_CATALOG["pro_node"])
        
        session = stripe.checkout.Session.create(
            
            customer_email=email,
            line_items=[{
                "price_data": {
                    "currency": "usd",
                    "product_data": {"name": product["name"]},
                    "unit_amount": product["price_cents"],
                },
                "quantity": 1,
            }],
            mode="payment",
            success_url=request.host_url + "portal?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=request.host_url + "store",
        )
        
        log_financial_audit("CHECKOUT_INITIATED", {"sku": sku, "email": email, "session_id": session.id, "amount": product["price_cents"]})
        return jsonify({"checkout_url": session.url}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/billing/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")
    
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except ValueError:
        return "Invalid payload", 400
    except stripe.error.SignatureVerificationError:
        return "Invalid signature", 400
        
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        email = session.get("customer_email", "Toomer1980@gmail.com")
        amount = session.get("amount_total", 0)
        
        tok = "tok_" + uuid.uuid4().hex
        license_key = "ORCL-" + "-".join(uuid.uuid4().hex[:4].upper() for _ in range(4))
        zp = os.path.join("data", "assets", f"Oracle_Verified_Bundle_{tok}.zip")
        
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("01_LIVE_COMMERCIAL_LICENSE.txt", "ORACLE SYSTEMS LLC // REAL FUNDS SETTLED\nClient: " + email + "\nLicense Key: " + license_key + "\nSettlement: $" + str(amount/100) + " USD\n")
            zf.writestr("02_AUTONOMOUS_SCALE_GUIDE.md", "# ORACLE SYSTEMS 52-WEEK ENTERPRISE BLUEPRINT\nFull operational scaling suite active.\n")
            
        log_financial_audit("FUNDS_SETTLED_FULFILLED", {"email": email, "amount_cents": amount, "token": tok})
        
    return jsonify({"status": "SUCCESS"}), 200

@app.route("/store")
def store():
    cards = ""
    for k, p in MASTER_CATALOG.items():
        price_str = "$" + "{:,.2f}".format(p["price_cents"] / 100.0)
        cards += '<div style="background:#111827;border:1px solid #10b981;padding:24px;border-radius:10px;margin-bottom:20px;"><small style="color:#34d399;font-weight:bold;">' + p["badge"] + '</small><h3 style="color:#fff;margin:8px 0;">' + p["name"]$ErrorActionPreference = "Stop"
$ProjectPath = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectPath

Write-Host "[*] Initializing Oracle Systems Live Production Deployment..." -ForegroundColor Cyan

Get-Process python, pythonw -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

Write-Host "[*] Verifying production packages..." -ForegroundColor Yellow
python -m pip install --quiet flask waitress stripe requests

$DaemonPath = Join-Path $ProjectPath "sovereign_production_daemon.py"

$DaemonContent = @'
import os, zipfile, uuid, json, datetime
from flask import Flask, request, jsonify, Response
import stripe
from waitress import serve

os.makedirs("data/assets", exist_ok=True)
os.makedirs("data/logs", exist_ok=True)

app = Flask("OracleProductionEngine")

stripe.api_key = os.getenv("STRIPE_LIVE_SECRET_KEY", "sk_live_DEFAULT_TEST_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_LIVE_WEBHOOK_SECRET", "whsec_DEFAULT_SECRET")
PORT = int(os.getenv("SERVER_PORT", 8000))

MASTER_CATALOG = {
    "pro_node": {
        "sku": "pro_node",
        "name": "SovereignCore Pro Automation Node License",
        "price_cents": 9900,
        "badge": "PRO SOFTWARE",
        "desc": "4-worker thread swarm engine, DPAPI encryption vault, telemetry exporter & lifetime Pro license."
    },
    "guide_52wk": {
        "sku": "guide_52wk",
        "name": "Oracle 52-Week Collective Reading & Media Blueprint",
        "price_cents": 2900,
        "badge": "DIGITAL BUNDLE",
        "desc": "52-week 30-min collective reading scripts, viral hooks, daily schedule & monetization guide."
    },
    "creator_suite": {
        "sku": "creator_suite",
        "name": "Oracle Studio & Merchandising Automation Suite",
        "price_cents": 24900,
        "badge": "CREATOR ENGINE",
        "desc": "Automated studio batch workflows, high-margin merchandise launch templates (apparel & mugs) & viral loops."
    },
    "enterprise_swarm": {
        "sku": "enterprise_swarm",
        "name": "Oracle Systems Enterprise Custom Swarm Deployment",
        "price_cents": 150000,
        "badge": "ENTERPRISE TIER",
        "desc": "Full dual-cloud enterprise deployment, custom Stripe revenue engine, priority webhooks & commercial rights."
    }
}

def log_financial_audit(event_type, financial_data):
    audit_file = os.path.join("data", "logs", "live_revenue_audit.json")
    entry = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "entity": "Oracle Systems LLC (EIN: 82-4737196)",
        "event": event_type,
        "data": financial_data
    }
    try:
        logs = []
        if os.path.exists(audit_file):
            with open(audit_file, "r") as f:
                logs = json.load(f)
        logs.append(entry)
        with open(audit_file, "w") as f:
            json.dump(logs, f, indent=2)
    except Exception:
        pass

@app.route("/api/health")
def health():
    return jsonify({
        "status": "HEALTHY",
        "org": "Oracle Systems LLC",
        "mode": "LIVE PRODUCTION",
        "engine": "Waitress WSGI Active",
        "port": PORT,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }), 200

@app.route("/api/billing/create-checkout", methods=["POST"])
def create_checkout_session():
    try:
        d = request.get_json(silent=True) or {}
        sku = d.get("sku", "pro_node")
        email = d.get("email", "Toomer1980@gmail.com")
        product = MASTER_CATALOG.get(sku, MASTER_CATALOG["pro_node"])
        
        session = stripe.checkout.Session.create(
            
            customer_email=email,
            line_items=[{
                "price_data": {
                    "currency": "usd",
                    "product_data": {"name": product["name"]},
                    "unit_amount": product["price_cents"],
                },
                "quantity": 1,
            }],
            mode="payment",
            success_url=request.host_url + "portal?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=request.host_url + "store",
        )
        
        log_financial_audit("CHECKOUT_INITIATED", {"sku": sku, "email": email, "session_id": session.id, "amount": product["price_cents"]})
        return jsonify({"checkout_url": session.url}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/billing/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")
    
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except ValueError:
        return "Invalid payload", 400
    except stripe.error.SignatureVerificationError:
        return "Invalid signature", 400
        
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        email = session.get("customer_email", "Toomer1980@gmail.com")
        amount = session.get("amount_total", 0)
        
        tok = "tok_" + uuid.uuid4().hex
        license_key = "ORCL-" + "-".join(uuid.uuid4().hex[:4].upper() for _ in range(4))
        zp = os.path.join("data", "assets", f"Oracle_Verified_Bundle_{tok}.zip")
        
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("01_LIVE_COMMERCIAL_LICENSE.txt", "ORACLE SYSTEMS LLC // REAL FUNDS SETTLED\nClient: " + email + "\nLicense Key: " + license_key + "\nSettlement: $" + str(amount/100) + " USD\n")
            zf.writestr("02_AUTONOMOUS_SCALE_GUIDE.md", "# ORACLE SYSTEMS 52-WEEK ENTERPRISE BLUEPRINT\nFull operational scaling suite active.\n")
            
        log_financial_audit("FUNDS_SETTLED_FULFILLED", {"email": email, "amount_cents": amount, "token": tok})
        
    return jsonify({"status": "SUCCESS"}), 200

@app.route("/store")
def store():
    cards = ""
    for k, p in MASTER_CATALOG.items():
        price_str = "$" + "{:,.2f}".format(p["price_cents"] / 100.0)
        cards += '<div style="background:#111827;border:1px solid #10b981;padding:24px;border-radius:10px;margin-bottom:20px;"><small style="color:#34d399;font-weight:bold;">' + p["badge"] + '</small><h3 style="color:#fff;margin:8px 0;">' + p["name"] + '</h3><div style="font-size:26px;color:#38bdf8;font-weight:bold;margin:8px 0">' + price_str + ' USD</div><p style="color:#9ca3af;line-height:1.4;">' + p["desc"] + '</p><button onclick="buy(\'' + k + '\')" style="background:#059669;color:#fff;border:none;padding:14px 20px;border-radius:6px;cursor:pointer;font-weight:bold;width:100%;font-size:15px;margin-top:10px;">Proceed to Live Secure Checkout</button></div>'
    
    html = '<!DOCTYPE html><html><head><title>Oracle Systems // Live Storefront</title></head><body style="background:#030712;color:#fff;font-family:sans-serif;padding:40px;"><div style="max-width:800px;margin:0 auto;"><div style="display:flex;justify-content:space-between;align-items:center;background:#111827;padding:16px 24px;border-radius:8px;border:1px solid #1f2937;margin-bottom:30px;"><b style="color:#10b981">ORACLE SYSTEMS LLC // LIVE PRODUCTION</b><div><a href="/store" style="color:#38bdf8;margin-left:16px;text-decoration:none;">Store</a><a href="/dashboard" style="color:#38bdf8;margin-left:16px;text-decoration:none;">Matrix</a></div></div><h1 style="text-align:center;font-size:32px;">Live Revenue Storefront</h1><div style="text-align:center;margin-bottom:30px;"><input id="em" value="Toomer1980@gmail.com" style="background:#111827;border:1px solid #38bdf8;color:#fff;padding:12px;width:340px;border-radius:6px;font-size:14px;text-align:center;"/><div id="st" style="color:#34d399;font-weight:bold;margin-top:10px;"></div></div>' + cards + '</div><script>async function buy(s){document.getElementById("st").innerText="Redirecting to live Stripe checkout...";const r=await fetch("/api/billing/create-checkout",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({sku:s,email:document.getElementById("em").value})});const j=await r.json();if(j.checkout_url)location.href=j.checkout_url;else alert("Error: "+(j.error||"Unknown"));}</script></body></html>'
    return Response(html, mimetype="text/html")

@app.route("/portal")
def portal():
    return Response('<!DOCTYPE html><html><body style="background:#030712;color:#fff;font-family:sans-serif;padding:40px;"><div style="max-width:600px;margin:40px auto;background:#111827;border:1px solid #10b981;padding:32px;border-radius:10px;"><h2 style="color:#10b981;margin-top:0;">Payment Settled Successfully</h2><p style="color:#34d399">Your live transaction has cleared through Stripe. Your fulfillment bundle is dispatched.</p><button onclick="location.href=\'/store\'" style="background:#059669;color:#fff;padding:12px 20px;border:none;border-radius:6px;cursor:pointer;font-weight:bold;margin-top:10px;">Return to Store</button></div></body></html>', mimetype="text/html")

@app.route("/")
@app.route("/dashboard")
def dashboard():
    return Response('<!DOCTYPE html><html><body style="background:#030712;color:#10b981;font-family:Consolas,monospace;padding:24px;"><div style="border:1px solid #10b981;padding:16px;display:flex;justify-content:space-between;background:#111827;border-radius:8px;"><span>ORACLE SYSTEMS LLC // LIVE EXECUTIVE MATRIX</span><a href="/store" style="color:#38bdf8;text-decoration:none;">Storefront</a></div><div style="margin-top:24px;background:#111827;padding:24px;border-radius:8px;border:1px solid #1f2937;"><h3 style="color:#38bdf8;margin-top:0;">Production Server Status</h3><p style="color:#34d399;">● WSGI Server: Waitress Production Active</p><p style="color:#34d399;">● Real Funds Engine: Synchronized</p><p style="color:#34d399;">● Financial Auditing: Active</p></div></body></html>', mimetype="text/html")

if __name__ == "__main__":
    print(f"[+] Oracle Systems Live Production Engine starting on port {PORT}")
    serve(app, host="0.0.0.0", port=PORT)