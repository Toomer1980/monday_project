import os, sys, logging, stripe
BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore" if os.name == "nt" and os.path.exists(r"C:\Users\toome\Desktop\SovereignCore") else os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(BASE_DIR, "modules"))
import vault

def register_cloud_webhook(cloud_url, stripe_key=None):
    key = stripe_key or json.load(open('C:/Users/toome/Desktop/SovereignCore/.stripe_env.json'))['STRIPE_SECRET_KEY'] or os.environ.get("STRIPE_SECRET_KEY")
    if not key or "mock" in key:
        raise ValueError("Save your real STRIPE_SECRET_KEY in the Vault first.")
    stripe.api_key = key
    url = str(cloud_url).rstrip("/")
    if not url.endswith("/api/billing/stripe-webhook"):
        url += "/api/billing/stripe-webhook"
    ep = stripe.WebhookEndpoint.create(url=url, enabled_events=["checkout.session.completed"])
    if ep.get("secret"):
        vault.set_secret("STRIPE_WEBHOOK_SECRET", ep.get("secret"))
    vault.set_secret("CLOUD_WEBHOOK_URL", url)
    return {"id": ep.get("id"), "url": url}
def verify_stripe_webhook_event(payload_bytes, sig_header, webhook_secret, tolerance_sec=300):
    """Verify Stripe-Signature header (t=...,v1=...) and parse event payload."""
    if isinstance(payload_bytes, str):
        payload_bytes = payload_bytes.encode("utf-8")
    if not sig_header or not webhook_secret:
        raise ValueError("Missing Stripe-Signature header or webhook secret")
    try:
        return stripe.Webhook.construct_event(payload_bytes, sig_header, webhook_secret, tolerance=tolerance_sec)
    except AttributeError:
        parts = {}
        v1_sigs = []
        for item in str(sig_header).split(","):
            if "=" in item:
                k, v = item.strip().split("=", 1)
                if k == "t":
                    parts["t"] = v
                elif k == "v1":
                    v1_sigs.append(v)
        if "t" not in parts or not v1_sigs:
            raise ValueError("Invalid Stripe-Signature format")
        ts = int(parts["t"])
        if abs(int(time.time()) - ts) > tolerance_sec:
            raise ValueError("Stripe webhook timestamp outside tolerance")
        signed_payload = f"{ts}.".encode("utf-8") + payload_bytes
        expected = hmac.new(webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
        if not any(hmac.compare_digest(expected, s) for s in v1_sigs):
            raise ValueError("Stripe webhook signature mismatch")
        return json.loads(payload_bytes.decode("utf-8"))
