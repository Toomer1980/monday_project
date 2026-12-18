import base64
import json
import os
import time
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
STATE_FP = os.path.join(ROOT, "data", "cart_recovery_sent.json")
OWNER_EMAILS = {"toomer1980@gmail.com", "ttoomer1027@gmail.com"}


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


def send_recovery_email(to_addr: str, sku: str, amount_usd: float) -> str:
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

    link = f"https://sovereigncore-gateway.onrender.com/catalog?sku={sku}&src=cart_recovery"
    body = (
        f"Hi there,\n\nYou left {sku} (${amount_usd:,.2f} USD) waiting in your Oracle Systems LLC checkout.\n"
        f"Complete your reservation in 1 click here:\n{link}\n\n"
        "Reply directly if you had any questions.\n- Thomas Toomer | Oracle Systems LLC"
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = to_addr
    msg["Subject"] = f"Your Oracle Systems reservation ({sku}) is still open"
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post("https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                      headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"}, json={"raw": raw}, timeout=20)
    return r.json().get("id", "") if r.status_code == 200 else ""


def main():
    sk = load_stripe_key()
    if not sk:
        print("[CART RECOVERY] No live Stripe key found.")
        return
    import stripe
    stripe.api_key = sk
    now_ts = time.time()
    sessions = [s.to_dict() for s in stripe.checkout.Session.list(limit=30).data]
    paid_keys = {
        f"{(((s.get('customer_details') or {}).get('email')) or s.get('customer_email') or '').lower().strip()}|{(s.get('metadata') or {}).get('sku', 'unknown')}"
        for s in sessions if s.get("payment_status") == "paid"
    }
    sent_state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    sent_now, eligible = 0, 0
    for s in sessions:
        if s.get("payment_status") == "paid":
            continue
        age_sec = now_ts - float(s.get("created") or now_ts)
        if age_sec < 7200 or age_sec > 7 * 86400:
            continue
        em = (((s.get("customer_details") or {}).get("email")) or s.get("customer_email") or "").lower().strip()
        if not em or "@" not in em or em in OWNER_EMAILS:
            continue
        sku = (s.get("metadata") or {}).get("sku", "CDX-001")
        key = f"{em}|{sku}"
        if key in paid_keys:
            continue
        prev = sent_state.get(key)
        if prev and (now_ts - float(prev.get("sent_epoch") or 0)) < 7 * 86400:
            continue
        eligible += 1
        mid = send_recovery_email(em, sku, round((s.get("amount_total") or 0) / 100.0, 2))
        if mid:
            sent_state[key] = {"sent_epoch": now_ts, "sent_utc": datetime.now(timezone.utc).isoformat(), "gmail_id": mid, "sku": sku}
            sent_now += 1
    json.dump(sent_state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[CART RECOVERY LIVE] Audited={len(sessions)} sessions | EligibleAbandoned={eligible} | Sent={sent_now}")


if __name__ == "__main__":
    main()