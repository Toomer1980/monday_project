import json
import os
import random
import re
import secrets
import smtplib
import sqlite3
from datetime import datetime, timezone
from email.message import EmailMessage
from flask import Flask, Response, jsonify, request, send_file

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATHS = [
    os.path.join(BASE_DIR, "config", "revenue_streams_100_catalog.json"),
    os.path.join(BASE_DIR, "data", "revenue_streams_100_catalog.json"),
]
B2B_LEADS_PATH = os.path.join(BASE_DIR, "data", "verified_b2b_agency_leads.json")
VERIFIED_SESSIONS_PATH = os.path.join(BASE_DIR, "data", "verified_sessions.json")
ORDERS_DB_PATH = os.path.join(BASE_DIR, "data", "stream_orders.db")
LEARNING_DB_PATH = os.path.join(BASE_DIR, "data", "stream_learning_engine.db")
DRAFTS_DIR = os.path.join(BASE_DIR, "deliverables", "b2b_drafts")
ORDERS_DIR = os.path.join(BASE_DIR, "deliverables", "orders")
EXTRA_ENV_PATHS = [r"C:\Users\toome\LocalAI_Core\.env"]
DEFAULT_TAX_CODE = "txcd_10000000"

app = Flask(__name__)


def _conn(db_path):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    return con


def init_dbs():
    with _conn(ORDERS_DB_PATH) as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                session_id TEXT NOT NULL UNIQUE,
                sku TEXT NOT NULL,
                product_name TEXT NOT NULL,
                customer_email TEXT DEFAULT '',
                amount_cents INTEGER NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'usd',
                mode TEXT NOT NULL DEFAULT 'payment',
                payment_status TEXT NOT NULL DEFAULT 'paid',
                license_key TEXT NOT NULL,
                fulfillment_file TEXT NOT NULL,
                delivery_status TEXT NOT NULL DEFAULT 'STORED_LOCAL_PORTAL',
                source TEXT NOT NULL DEFAULT 'webhook'
            );
            """
        )
    with _conn(LEARNING_DB_PATH) as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS stream_bandit (
                sku TEXT PRIMARY KEY,
                wave TEXT NOT NULL,
                impressions INTEGER NOT NULL DEFAULT 0,
                clicks INTEGER NOT NULL DEFAULT 0,
                pitches_sent INTEGER NOT NULL DEFAULT 0,
                replies INTEGER NOT NULL DEFAULT 0,
                checkouts_started INTEGER NOT NULL DEFAULT 0,
                paid_orders INTEGER NOT NULL DEFAULT 0,
                net_usd REAL NOT NULL DEFAULT 0.0,
                alpha REAL NOT NULL DEFAULT 1.5,
                beta REAL NOT NULL DEFAULT 1.5,
                last_score REAL NOT NULL DEFAULT 0.5,
                updated_utc TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS outreach_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prospect_key TEXT NOT NULL UNIQUE,
                company TEXT NOT NULL,
                email TEXT NOT NULL,
                sku TEXT NOT NULL,
                touch_stage INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'QUEUED',
                last_touch_utc TEXT,
                next_touch_utc TEXT,
                last_draft_file TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS engine_cycles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                summary_json TEXT NOT NULL
            );
            """
        )


def load_catalog() -> dict:
    for fp in CATALOG_PATHS:
        if os.path.exists(fp):
            return json.load(open(fp, encoding="utf-8-sig"))
    return {"org": "Oracle Systems LLC", "version": "4.0", "total_streams": 0, "streams": []}


def ensure_bandit_seeded():
    init_dbs()
    cat = load_catalog()
    now = datetime.now(timezone.utc).isoformat()
    with _conn(LEARNING_DB_PATH) as con:
        for s in cat.get("streams", []):
            con.execute(
                "INSERT OR IGNORE INTO stream_bandit (sku, wave, updated_utc) VALUES (?, ?, ?)",
                (s["sku"], s.get("wave", "WAVE_1_19"), now),
            )


def record_bandit_event(sku: str, event: str, usd: float = 0.0):
    ensure_bandit_seeded()
    now = datetime.now(timezone.utc).isoformat()
    with _conn(LEARNING_DB_PATH) as con:
        row = con.execute("SELECT * FROM stream_bandit WHERE sku = ?", (sku,)).fetchone()
        if not row:
            return
        imp, clk, pit, rep, chk, paid, net = (
            row["impressions"], row["clicks"], row["pitches_sent"],
            row["replies"], row["checkouts_started"], row["paid_orders"], row["net_usd"]
        )
        if event == "impression":
            imp += 1
        elif event == "click":
            clk += 1
        elif event == "pitch":
            pit += 1
        elif event == "reply":
            rep += 1
        elif event == "checkout":
            chk += 1
        elif event == "paid":
            paid += 1
            net += float(usd)

        alpha = 1.5 + clk * 0.20 + rep * 1.50 + chk * 0.80 + paid * 6.0 + min(net / 500.0, 25.0)
        beta = 1.5 + max(0, imp - clk) * 0.03 + max(0, pit - rep) * 0.08 + max(0, chk - paid) * 0.15
        score = round(alpha / (alpha + beta), 4)
        con.execute(
            """
            UPDATE stream_bandit
            SET impressions=?, clicks=?, pitches_sent=?, replies=?, checkouts_started=?,
                paid_orders=?, net_usd=?, alpha=?, beta=?, last_score=?, updated_utc=?
            WHERE sku=?
            """,
            (imp, clk, pit, rep, chk, paid, round(net, 2), round(alpha, 3), round(beta, 3), score, now, sku),
        )


def get_bandit_map() -> dict:
    ensure_bandit_seeded()
    with _conn(LEARNING_DB_PATH) as con:
        rows = con.execute("SELECT * FROM stream_bandit").fetchall()
    return {r["sku"]: dict(r) for r in rows}


def load_env_value(key_names):
    for k in key_names:
        v = os.environ.get(k, "").strip()
        if v:
            return v
    env_files = [os.path.join(BASE_DIR, r) for r in (".env", "(2).env", "env.txt")] + [p for p in EXTRA_ENV_PATHS if os.path.exists(p)]
    for fp in env_files:
        if not os.path.exists(fp):
            continue
        for ln in open(fp, encoding="utf-8-sig", errors="replace").read().splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            if k.strip() in key_names:
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    return ""


def _extract_keys_from_obj(obj):
    sk_live, rk_live, sk_test = "", "", ""
    if isinstance(obj, dict):
        for v in obj.values():
            a, b, c = _extract_keys_from_obj(v)
            sk_live = sk_live or a; rk_live = rk_live or b; sk_test = sk_test or c
    elif isinstance(obj, list):
        for item in obj:
            a, b, c = _extract_keys_from_obj(item)
            sk_live = sk_live or a; rk_live = rk_live or b; sk_test = sk_test or c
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
    candidates = []
    for k in ("STRIPE_SECRET_KEY", "STRIPE_API_KEY", "STRIPE_LIVE_KEY", "STRIPE_LIVE_SECRET_KEY"):
        v = os.environ.get(k, "").strip()
        if v.startswith(("sk_live_", "rk_live_", "sk_test_")) and len(v) > 20:
            candidates.append((v, f"env:{k}"))

    for rel in (".stripe_env.json", "config/stripe_env.json", "config/stripe.json"):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            try:
                a, b, c = _extract_keys_from_obj(json.load(open(fp, encoding="utf-8-sig", errors="replace")))
                if a: candidates.append((a, rel))
                if b: candidates.append((b, rel))
                if c: candidates.append((c, rel))
            except Exception:
                pass

    env_files = [os.path.join(BASE_DIR, r) for r in (".env", "(2).env", "env.txt")] + [p for p in EXTRA_ENV_PATHS if os.path.exists(p)]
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
    env_pub = os.environ.get("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    if env_pub.startswith("http"):
        return env_pub
    url_re = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:/[^\s]*)?$")
    for rel in ("CURRENT_STORE_URL.txt", "config/public_url.txt"):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            u = open(fp, encoding="utf-8-sig", errors="replace").read().strip().rstrip("/")
            if url_re.match(u):
                return re.sub(r"/(?:store|catalog|portal|dashboard)$", "", u)
    return "http://127.0.0.1:8010"


def send_receipt_email(to_email: str, subject: str, body: str) -> bool:
    if not to_email or "@" not in to_email:
        return False
    smtp_user = load_env_value(("SMTP_USER", "GMAIL_USER", "EMAIL_USER"))
    smtp_pass = load_env_value(("SMTP_PASS", "GMAIL_APP_PASSWORD", "SMTP_PASSWORD"))
    smtp_host = load_env_value(("SMTP_HOST",)) or "smtp.gmail.com"
    smtp_port = int(load_env_value(("SMTP_PORT",)) or "465")
    if not smtp_user or not smtp_pass:
        return False
    try:
        msg = EmailMessage()
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as srv:
            srv.login(smtp_user, smtp_pass)
            srv.send_message(msg)
        return True
    except Exception:
        return False


def fulfill_paid_session(sess_dict: dict, source: str = "webhook") -> dict:
    init_dbs()
    session_id = str(sess_dict.get("id") or "").strip()
    if not session_id:
        raise ValueError("Missing session id")
    payment_status = str(sess_dict.get("payment_status") or "").lower()
    if payment_status not in ("paid", "no_payment_required"):
        return {"ok": False, "fulfilled": False, "payment_status": payment_status, "error": "Session not paid"}

    with _conn(ORDERS_DB_PATH) as con:
        existing = con.execute("SELECT * FROM orders WHERE session_id = ?", (session_id,)).fetchone()
        if existing:
            rec = dict(existing)
            rec["ok"] = True; rec["fulfilled"] = True; rec["idempotent_replay"] = True
            rec["download_url"] = f"/api/streams/download/{session_id}"
            return rec

    meta = sess_dict.get("metadata") or {}
    sku = str(meta.get("sku") or "unknown_sku").strip()
    cat = load_catalog()
    item = next((s for s in cat.get("streams", []) if s["sku"] == sku), None)
    product_name = item["name"] if item else sku
    cust = sess_dict.get("customer_details") or {}
    customer_email = str(cust.get("email") or sess_dict.get("customer_email") or "").strip()
    amount_cents = int(sess_dict.get("amount_total") or (item["price_cents"] if item else 0))
    currency = str(sess_dict.get("currency") or "usd").lower()
    mode = str(sess_dict.get("mode") or (item.get("mode") if item else "payment"))

    sku_tag = re.sub(r"[^A-Z0-9]+", "", sku.upper())[:8] or "ITEM"
    license_key = f"ORCL-{sku_tag}-{secrets.token_hex(4).upper()}-{secrets.token_hex(4).upper()}"
    now_utc = datetime.now(timezone.utc).isoformat()

    os.makedirs(ORDERS_DIR, exist_ok=True)
    safe_sid = re.sub(r"[^A-Za-z0-9_-]+", "", session_id)[:80]
    artifact_path = os.path.join(ORDERS_DIR, f"{safe_sid}_fulfillment.txt")
    playbook = (item or {}).get("fulfillment") or "Order verified. Contact Toomer1980@gmail.com with your License Key."

    receipt_body = (
        "============================================================\n"
        "ORACLE SYSTEMS LLC // VERIFIED ORDER & LICENSE CERTIFICATE\n"
        "============================================================\n"
        f"Fulfilled UTC : {now_utc}\n"
        f"Session ID    : {session_id}\n"
        f"Product       : {product_name}\n"
        f"SKU           : {sku}\n"
        f"Amount Paid   : ${amount_cents / 100.0:,.2f} {currency.upper()}\n"
        f"Customer      : {customer_email or 'Not provided'}\n"
        f"License Key   : {license_key}\n"
        "------------------------------------------------------------\n"
        f"{playbook}\n"
        "------------------------------------------------------------\n"
        "Support: Thomas Toomer II | Oracle Systems LLC | Toomer1980@gmail.com\n"
    )
    with open(artifact_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(receipt_body)

    emailed = send_receipt_email(customer_email, f"Oracle Systems LLC Order Confirmed: {product_name} ({license_key})", receipt_body)
    delivery_status = "EMAILED_AND_STORED" if emailed else "STORED_LOCAL_PORTAL"
    rel_artifact = os.path.relpath(artifact_path, BASE_DIR)

    with _conn(ORDERS_DB_PATH) as con:
        con.execute(
            """
            INSERT INTO orders (
                ts_utc, session_id, sku, product_name, customer_email,
                amount_cents, currency, mode, payment_status,
                license_key, fulfillment_file, delivery_status, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (now_utc, session_id, sku, product_name, customer_email, amount_cents, currency, mode, payment_status, license_key, rel_artifact, delivery_status, source),
        )

    record_bandit_event(sku, "paid", usd=amount_cents / 100.0)

    try:
        cur = json.load(open(VERIFIED_SESSIONS_PATH, encoding="utf-8-sig")) if os.path.exists(VERIFIED_SESSIONS_PATH) else {}
        if isinstance(cur, dict) and session_id not in cur:
            cur[session_id] = {"sku": sku, "customer_email": customer_email, "amount_cents": amount_cents, "license_key": license_key, "fulfilled_utc": now_utc}
            with open(VERIFIED_SESSIONS_PATH, "w", encoding="utf-8", newline="\n") as f:
                json.dump(cur, f, indent=2)
    except Exception:
        pass

    return {
        "ok": True, "fulfilled": True, "idempotent_replay": False, "ts_utc": now_utc,
        "session_id": session_id, "sku": sku, "product_name": product_name,
        "customer_email": customer_email, "amount_cents": amount_cents,
        "license_key": license_key, "delivery_status": delivery_status,
        "download_url": f"/api/streams/download/{session_id}",
    }


@app.route("/favicon.ico")
def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#030712"/><circle cx="32" cy="32" r="20" fill="none" stroke="#34d399" stroke-width="5"/></svg>'
    return Response(svg, mimetype="image/svg+xml")


@app.route("/api/health")
def api_health():
    cat = load_catalog()
    return jsonify({
        "ok": True,
        "service": "sovereigncore-gateway",
        "org": cat.get("org", "Oracle Systems LLC"),
        "version": "4.0",
        "total_streams": len(cat.get("streams") or []),
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/streams/status")
def api_status():
    ensure_bandit_seeded()
    cat = load_catalog()
    val, mode, src = load_stripe_key()
    whsec = load_env_value(("STRIPE_WEBHOOK_SECRET", "STRIPE_STREAMS_WEBHOOK_SECRET"))
    with _conn(ORDERS_DB_PATH) as con:
        order_count, rev_cents = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_cents),0) FROM orders").fetchone()
    with _conn(LEARNING_DB_PATH) as con:
        top3 = [dict(r) for r in con.execute("SELECT sku, wave, clicks, checkouts_started, paid_orders, last_score FROM stream_bandit ORDER BY last_score DESC LIMIT 3").fetchall()]
    return jsonify({
        "org": cat.get("org"),
        "version": "4.0",
        "port": int(os.environ.get("PORT", "8010")),
        "streams_count": len(cat.get("streams") or []),
        "waves": cat.get("waves") or {},
        "stripe_key_mode": mode,
        "stripe_key_prefix": val[:7] if val else "none",
        "stripe_key_source": src,
        "webhook_secret_configured": bool(whsec.startswith("whsec_")),
        "fulfilled_orders_count": order_count,
        "verified_revenue_usd": round(rev_cents / 100.0, 2),
        "top_bandit_streams": top3,
        "public_url": get_public_base_url(),
        "ts_utc": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/streams/list")
def api_list():
    cat = load_catalog()
    bmap = get_bandit_map()
    enriched = []
    for s in cat.get("streams", []):
        row = dict(s)
        b = bmap.get(s["sku"]) or {}
        row["ai_score"] = b.get("last_score", 0.5)
        row["clicks"] = b.get("clicks", 0)
        row["paid_orders"] = b.get("paid_orders", 0)
        enriched.append(row)
    out = dict(cat)
    out["streams"] = enriched
    return jsonify(out)


@app.route("/api/streams/bandit")
def api_bandit():
    ensure_bandit_seeded()
    with _conn(LEARNING_DB_PATH) as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM stream_bandit ORDER BY last_score DESC, paid_orders DESC LIMIT 25").fetchall()]
    return jsonify({"ok": True, "top_25": rows})


@app.route("/api/streams/track", methods=["POST"])
def api_track():
    data = request.get_json(silent=True) or {}
    sku = (data.get("sku") or "").strip()
    ev = (data.get("event") or "click").strip().lower()
    if sku and ev in ("impression", "click", "reply"):
        record_bandit_event(sku, ev)
        return jsonify({"ok": True, "sku": sku, "event": ev})
    return jsonify({"ok": False, "error": "Invalid sku or event"}), 400


@app.route("/api/streams/orders")
def api_orders():
    init_dbs()
    with _conn(ORDERS_DB_PATH) as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 50").fetchall()]
        tot, rev = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_cents),0) FROM orders").fetchone()
    return jsonify({"ok": True, "total_orders": tot, "total_revenue_usd": round(rev / 100.0, 2), "orders": rows})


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
        return jsonify({"ok": False, "error": "STRIPE_SECRET_KEY not configured on this host"}), 400

    try:
        import stripe
        stripe.api_key = sk
        tax_code = item.get("tax_code") or DEFAULT_TAX_CODE
        price_data = {
            "currency": "usd",
            "product_data": {"name": item["name"], "description": item["desc"], "tax_code": tax_code},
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
            "metadata": {"sku": sku, "wave": item.get("wave", ""), "org": "Oracle Systems LLC"},
        }
        if email and "@" in email:
            kwargs["customer_email"] = email

        try:
            sess = stripe.checkout.Session.create(**kwargs)
        except Exception as first_err:
            if "managed_payments" in str(first_err).lower() or "tax_code" in str(first_err).lower():
                kwargs["managed_payments"] = {"enabled": False}
                sess = stripe.checkout.Session.create(**kwargs)
            else:
                raise

        record_bandit_event(sku, "checkout")
        return jsonify({
            "ok": True, "mode": mode, "source": src, "tax_code": tax_code,
            "checkout_url": sess.url, "session_id": sess.id, "sku": sku,
        })
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 500


@app.route("/api/streams/webhook", methods=["POST"])
def api_webhook():
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature", "").strip()
    if not sig_header:
        return jsonify({"ok": False, "error": "Missing Stripe-Signature header"}), 400
    sk, _, _ = load_stripe_key()
    whsec = load_env_value(("STRIPE_WEBHOOK_SECRET", "STRIPE_STREAMS_WEBHOOK_SECRET"))
    try:
        import stripe
        stripe.api_key = sk
        if whsec and whsec.startswith("whsec_"):
            event = stripe.Webhook.construct_event(payload, sig_header, whsec)
            ev_type = event.get("type")
            data_obj = (event.get("data") or {}).get("object") or {}
        else:
            raw = json.loads(payload.decode("utf-8", errors="replace"))
            ev_type = raw.get("type")
            sid = str(((raw.get("data") or {}).get("object") or {}).get("id") or "")
            if not sk or not sid.startswith(("cs_live_", "cs_test_")):
                return jsonify({"ok": False, "error": "Unverified webhook rejected"}), 400
            data_obj = dict(stripe.checkout.Session.retrieve(sid))

        if ev_type == "checkout.session.completed":
            res = fulfill_paid_session(data_obj, source="stripe_webhook")
            return jsonify({"ok": True, "event": ev_type, "result": res})
        return jsonify({"ok": True, "ignored_event": ev_type})
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 400


@app.route("/api/streams/verify-session")
def api_verify_session():
    session_id = (request.args.get("session_id") or "").strip()
    if not session_id.startswith(("cs_live_", "cs_test_")):
        return jsonify({"ok": False, "error": "Invalid session_id"}), 400
    sk, _, _ = load_stripe_key()
    if not sk:
        return jsonify({"ok": False, "error": "Stripe key unavailable"}), 503
    try:
        import stripe
        stripe.api_key = sk
        sess = stripe.checkout.Session.retrieve(session_id)
        res = fulfill_paid_session(dict(sess), source="return_verify")
        return jsonify(res), (200 if res.get("ok") else 402)
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 400


@app.route("/api/streams/download/<session_id>")
def api_download(session_id):
    init_dbs()
    with _conn(ORDERS_DB_PATH) as con:
        row = con.execute("SELECT fulfillment_file, sku FROM orders WHERE session_id = ?", (session_id,)).fetchone()
    if not row:
        return jsonify({"ok": False, "error": "Fulfilled order not found"}), 404
    fp = os.path.join(BASE_DIR, row["fulfillment_file"])
    if not os.path.exists(fp):
        return jsonify({"ok": False, "error": "Artifact missing"}), 404
    return send_file(fp, as_attachment=True, download_name=f"OracleSystems_{row['sku']}_License.txt")


@app.route("/")
@app.route("/catalog")
@app.route("/store")
def web_catalog():
    cat = load_catalog()
    _, mode, _ = load_stripe_key()
    badge_color = "#34d399" if mode == "LIVE" else ("#f59e0b" if mode == "TEST" else "#f87171")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Oracle Systems LLC // 100-Stream Autonomous Revenue Hub v4.0</title>
<style>
  body {{ background:#020611; color:#e2f1ff; font-family:Consolas,'Segoe UI',sans-serif; margin:0; padding:22px; }}
  .top {{ max-width:1320px; margin:0 auto 16px; display:flex; justify-content:space-between; align-items:center; background:#091326; border:1px solid #1e3a5f; padding:16px 20px; border-radius:12px; flex-wrap:wrap; gap:12px; }}
  .filters {{ max-width:1320px; margin:0 auto 16px; display:flex; gap:8px; flex-wrap:wrap; align-items:center; }}
  .tab {{ background:#0b172c; color:#7dd3fc; border:1px solid #1e3a5f; padding:8px 13px; border-radius:8px; cursor:pointer; font-family:inherit; font-weight:bold; font-size:12px; }}
  .tab.active {{ background:#0284c7; color:#fff; border-color:#38bdf8; }}
  .grid {{ max-width:1320px; margin:0 auto; display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; }}
  .card {{ background:#0b1528; border:1px solid #1e3a5f; border-radius:12px; padding:18px; display:flex; flex-direction:column; gap:8px; }}
  .meta {{ display:flex; justify-content:space-between; font-size:11px; color:#34d399; font-weight:bold; }}
  .score {{ color:#f472b6; }}
  .price {{ font-size:24px; color:#38bdf8; font-weight:bold; }}
  .price span {{ font-size:12px; color:#94a3b8; font-weight:normal; }}
  h3 {{ margin:2px 0; font-size:15px; }}
  p {{ color:#94a3b8; font-size:12.5px; line-height:1.48; flex:1; margin:0; }}
  button.buy {{ background:#059669; color:#fff; border:none; border-radius:8px; padding:10px 12px; font-weight:bold; cursor:pointer; font-family:inherit; }}
  button.buy:hover {{ background:#10b981; }}
  input {{ background:#061020; border:1px solid #38bdf8; color:#fff; padding:8px 12px; border-radius:8px; font-family:inherit; font-size:12.5px; }}
  #msg {{ max-width:1320px; margin:0 auto 12px; color:#34d399; font-size:13px; }}
  #orderBox {{ max-width:1320px; margin:0 auto 16px; display:none; background:#052e16; border:1px solid #10b981; border-radius:12px; padding:16px 20px; line-height:1.6; }}
  #orderBox a {{ color:#38bdf8; font-weight:bold; }}
</style>
</head>
<body>
  <div class="top">
    <div>
      <b style="color:#34d399;font-size:16px;">ORACLE SYSTEMS LLC // 100-STREAM AUTONOMOUS REVENUE HUB v4.0</b>
      <span style="margin-left:10px;color:{badge_color};font-size:12px;font-weight:bold;">[STRIPE {mode}]</span>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <input id="searchBox" placeholder="Search 100 streams..." style="width:210px;" oninput="renderCards()" />
      <input id="custEmail" placeholder="Customer email (optional)" style="width:220px;" />
    </div>
  </div>
  <div class="filters">
    <button class="tab active" onclick="setWave('ALL', this)">ALL 100 STREAMS</button>
    <button class="tab" onclick="setWave('WAVE_1_19', this)">WAVE 1: CORE (1–19)</button>
    <button class="tab" onclick="setWave('WAVE_2_30', this)">WAVE 2: GROWTH (20–49)</button>
    <button class="tab" onclick="setWave('WAVE_3_50', this)">WAVE 3: SCALE (50–100)</button>
    <button class="tab" onclick="setWave('TOP_AI', this)" style="border-color:#f472b6;color:#fbcfe8;">BANDIT TOP 15</button>
    <span id="countLabel" style="margin-left:auto;color:#94a3b8;font-size:12px;"></span>
  </div>
  <div id="orderBox"></div>
  <div id="msg"></div>
  <div class="grid" id="grid"></div>
<script>
let allStreams = [];
let activeWave = 'ALL';

async function init() {{
  const r = await fetch('/api/streams/list');
  const j = await r.json();
  allStreams = j.streams || [];
  renderCards();
  checkPaidReturn();
}}

function setWave(w, btn) {{
  activeWave = w;
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderCards();
}}

function renderCards() {{
  const q = (document.getElementById('searchBox').value || '').toLowerCase().trim();
  let list = allStreams.slice();
  if (activeWave === 'TOP_AI') {{
    list.sort((a, b) => (b.ai_score || 0.5) - (a.ai_score || 0.5));
    list = list.slice(0, 15);
  }} else if (activeWave !== 'ALL') {{
    list = list.filter(s => s.wave === activeWave);
  }}
  if (q) {{
    list = list.filter(s => (s.name + ' ' + s.category + ' ' + s.desc + ' ' + s.sku).toLowerCase().includes(q));
  }}
  document.getElementById('countLabel').textContent = 'Showing ' + list.length + ' of ' + allStreams.length + ' active streams';
  document.getElementById('grid').innerHTML = list.map(s => {{
    const amt = (s.price_cents / 100.0).toLocaleString('en-US', {{minimumFractionDigits:2, maximumFractionDigits:2}});
    const suf = s.interval ? ('/' + s.interval) : ' one-time';
    const pct = Math.round((s.ai_score || 0.5) * 100);
    return `<div class="card">
      <div class="meta"><span>#${{String(s.stream_id).padStart(3,'0')}} // ${{s.badge}}</span><span class="score">AI ${{pct}}%</span></div>
      <h3>${{s.name}}</h3>
      <div class="price">$${{amt}}<span>${{suf}}</span></div>
      <p>${{s.desc}}</p>
      <button class="buy" onclick="buy('${{s.sku}}')">Launch Stripe Checkout</button>
    </div>`;
  }}).join('');
}}

async function buy(sku) {{
  const el = document.getElementById('msg');
  el.textContent = 'Creating live Stripe checkout session for ' + sku + '...';
  fetch('/api/streams/track', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify({{sku, event:'click'}}) }}).catch(()=>{{}});
  const r = await fetch('/api/streams/checkout', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ sku, email: document.getElementById('custEmail').value }})
  }});
  const j = await r.json();
  if (j.ok && j.checkout_url) {{ window.location.href = j.checkout_url; }}
  else {{ el.textContent = 'Checkout error: ' + (j.error || 'Unknown error'); }}
}}

async function checkPaidReturn() {{
  const p = new URLSearchParams(window.location.search);
  const sid = p.get('session_id');
  if (p.get('paid') === '1' && sid) {{
    const box = document.getElementById('orderBox');
    box.style.display = 'block';
    box.textContent = 'Verifying live payment & issuing license certificate...';
    const r = await fetch('/api/streams/verify-session?session_id=' + encodeURIComponent(sid));
    const j = await r.json();
    if (j.ok && j.fulfilled) {{
      box.innerHTML = '<b>ORDER VERIFIED & FULFILLED</b><br/>Product: ' + j.product_name +
        '<br/>License Key: <code style="color:#fde047;">' + j.license_key + '</code><br/>' +
        'Status: ' + j.delivery_status + ' | <a href="' + j.download_url + '">Download License Certificate (.txt)</a>';
    }} else {{
      box.textContent = 'Verification status: ' + (j.error || j.payment_status || 'Pending');
    }}
  }}
}}
init();
</script>
</body>
</html>"""
    return Response(html, mimetype="text/html")


if __name__ == "__main__":
    ensure_bandit_seeded()
    port = int(os.environ.get("PORT", "8010"))
    print(f"[+] Oracle Systems 100-Stream Autonomous Revenue Hub v4.0 online -> http://127.0.0.1:{port}/catalog")
    app.run(host="127.0.0.1", port=port, debug=False)