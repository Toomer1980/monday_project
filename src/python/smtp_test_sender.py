import datetime as dt
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage


def load_env(pdir):
    out = {}
    ep = os.path.join(pdir, ".env")
    if os.path.exists(ep):
        for ln in open(ep, "r", encoding="utf-8"):
            t = ln.strip()
            if t and not t.startswith("#") and "=" in t:
                k, v = t.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def send_with_failover(user, pwd, msg):
    ctx = ssl.create_default_context()
    errs = []
    # Attempt 1: Port 587 STARTTLS (most reliable on residential ISPs / Frontier DSL)
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as s:
            s.ehlo()
            s.starttls(context=ctx)
            s.ehlo()
            s.login(user, pwd)
            s.send_message(msg)
        return "Port 587 (STARTTLS)"
    except smtplib.SMTPAuthenticationError as ae:
        raise ae
    except Exception as e1:
        errs.append(f"587={e1}")

    # Attempt 2: Port 465 SSL
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20, context=ctx) as s:
            s.login(user, pwd)
            s.send_message(msg)
        return "Port 465 (SSL)"
    except smtplib.SMTPAuthenticationError as ae:
        raise ae
    except Exception as e2:
        errs.append(f"465={e2}")
        raise RuntimeError(" | ".join(errs))


def main():
    pdir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    recip = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else ""
    env = load_env(pdir)
    user = env.get("GMAIL_USER", "Toomer1980@gmail.com").strip()
    pwd  = (env.get("GMAIL_APP_PASSWORD", "") or "").replace(" ", "").strip()
    if not recip:
        recip = user

    if not user or "@" not in user:
        print(f"[FAIL] Invalid GMAIL_USER in .env ('{user}'). Run .\\setup_gmail_smtp.ps1")
        sys.exit(2)
    if len(pwd) != 16:
        print(f"[WARN] Stored GMAIL_APP_PASSWORD is {len(pwd)} chars (expected 16 letters).")

    pub_url = env.get("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = recip
    msg["Subject"] = "[SMTP TEST] Oracle Systems Pro_Node ($49,999) Outreach Pipeline Live"
    msg.set_content(
        f"Hi Thomas,\n\nYour Oracle Systems LLC Gmail SMTP pipeline is LIVE and verified.\n"
        f"Live 4D Storefront: {pub_url}/store\nLive Member Portal: {pub_url}/portal\n"
        f"Timestamp: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} EST\n"
    )
    try:
        via = send_with_failover(user, pwd, msg)
        print(f"[LIVE PASS] Delivered test email via {via} to {recip}! Check your inbox.")
    except smtplib.SMTPAuthenticationError as ae:
        err_s = ae.smtp_error.decode("utf-8", "ignore") if isinstance(ae.smtp_error, bytes) else str(ae.smtp_error)
        print(f"[AUTH FAIL] Google rejected login for {user}: {err_s}")
        print("  -> Create a fresh 16-letter App Password at https://myaccount.google.com/apppasswords and run .\\setup_gmail_smtp.ps1")
        sys.exit(3)
    except Exception as ex:
        print(f"[NET/SMTP FAIL] {ex}")
        print("  -> Tip: Verify Windows Firewall / antivirus Mail Shield is not blocking outbound Python TCP 587/465.")
        sys.exit(1)


if __name__ == "__main__":
    main()