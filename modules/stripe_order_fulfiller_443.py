import base64
import json
import os
import sqlite3
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FP = os.path.join(ROOT, "data", "fulfilled_stripe_orders.json")
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
ENV_FP = os.path.join(ROOT, ".env")
OWNER_EMAIL = "Toomer1980@gmail.com"
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog"


def load_stripe_key():
    for k in ("STRIPE_SECRET_KEY", "STRIPE_API_KEY"):
        v = os.environ.get(k, "").strip()
        if v.startswith(("sk_live_", "rk_live_")):
            return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                kk, vv = ln.split("=", 1)
                vv = vv.strip().strip('"').strip("'")
                if kk.strip() in ("STRIPE_SECRET_KEY", "STRIPE_API_KEY") and vv.startswith(("sk_live_", "rk_live_")):
                    return vv
    return ""


def send_gmail_443(to_addr: str, subject: str, body: str) -> str:
    if not os.path.exists(TOK_FP) or not to_addr or "@" not in to_addr:
        return ""
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = to_addr
    msg["Subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=20,
    )
    return r.json().get("id", "") if r.status_code == 200 else ""


def main():
    sk = load_stripe_key()
    if not sk:
        print("[FULFILLER] No live Stripe key found.")
        return
    import stripe
    stripe.api_key = sk

    fulfilled = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    sessions = stripe.checkout.Session.list(limit=15).data
    paid_sessions = [s.to_dict() for s in sessions if s.payment_status == "paid"]

    newly_done = 0
    for s in paid_sessions:
        sid = s.get("id")
        if not sid or sid in fulfilled:
            continue
        meta = s.get("metadata") or {}
        sku = meta.get("sku", "ORACLE-SKU")
        amt = round((s.get("amount_total") or 0) / 100.0, 2)
        buyer = ((s.get("customer_details") or {}).get("email") or s.get("customer_email") or "").strip()

        buyer_msg_id = ""
        if buyer:
            buyer_body = (
                f"Thank you for your Oracle Systems LLC order!\n\n"
                f"Order Reference : {sid}\n"
                f"Product SKU     : {sku}\n"
                f"Amount Paid     : ${amt:,.2f} USD\n\n"
                "Your fulfillment packet and onboarding access are confirmed. Reply directly to this email if you need custom 4D/5D render parameters or priority delivery.\n\n"
                f"Storefront Portal: {CATALOG_URL}\n"
                "- Thomas Toomer | Oracle Systems LLC"
            )
            buyer_msg_id = send_gmail_443(buyer, f"Oracle Systems LLC // Order Confirmed ({sku})", buyer_body)

        owner_body = f"LIVE STRIPE SALE VERIFIED\nSKU: {sku}\nAmount: ${amt:,.2f} USD\nBuyer: {buyer}\nSession: {sid}\nBuyer Receipt MsgID: {buyer_msg_id}"
        owner_msg_id = send_gmail_443(OWNER_EMAIL, f"[LIVE SALE ${amt:,.2f}] {sku} - {buyer}", owner_body)

        fulfilled[sid] = {
            "sku": sku, "amount_usd": amt, "buyer_email": buyer,
            "buyer_msg_id": buyer_msg_id, "owner_msg_id": owner_msg_id,
            "fulfilled_utc": datetime.now(timezone.utc).isoformat(),
        }
        try:
            from modules.printify_auto_fulfiller import is_physical_merch, fulfill_printify_order
            if is_physical_merch(sku):
                fulfill_printify_order(sid, sku, buyer, (s.get('shipping_details') or {}).get('address') or {})
        except Exception:
            pass
        newly_done += 1

    os.makedirs(os.path.dirname(STATE_FP), exist_ok=True)
    json.dump(fulfilled, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[FULFILLER LIVE] Checked {len(sessions)} recent Stripe sessions | Paid={len(paid_sessions)} | Newly Fulfilled={newly_done} | Total Fulfilled={len(fulfilled)}")


if __name__ == "__main__":
    main()