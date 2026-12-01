import argparse
import glob
import os
import re
import smtplib
import sqlite3
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
READY_BUNDLE = os.path.join(ROOT, "deliverables", "ready_to_send_today.txt")
LEARNING_DB = os.path.join(ROOT, "data", "stream_learning_engine.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
RENDER_CATALOG = "https://sovereigncore-gateway.onrender.com/catalog"
SELF_EMAILS = {"toomer1980@gmail.com"}


def load_env_map() -> dict:
    env = dict(os.environ)
    for fp in (r"C:\Users\toome\LocalAI_Core\.env", os.path.join(ROOT, ".env")):
        if not os.path.exists(fp):
            continue
        for raw in open(fp, encoding="utf-8-sig", errors="replace"):
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and v and k not in env:
                env[k] = v
    return env


def clean_text(s: str) -> str:
    s = re.sub(r"https://[A-Za-z0-9-]+\.trycloudflare\.com", "https://sovereigncore-gateway.onrender.com", s)
    return s.replace("\u2014", "--").replace("â€”", "--").replace("\u2019", "'").strip()


def ensure_dispatch_table():
    os.makedirs(os.path.dirname(LEARNING_DB), exist_ok=True)
    with sqlite3.connect(LEARNING_DB) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS dispatched_pitches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                recipient TEXT NOT NULL UNIQUE,
                subject TEXT NOT NULL,
                source_file TEXT NOT NULL,
                priority TEXT NOT NULL,
                mode TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )


def already_sent_recipients() -> set:
    ensure_dispatch_table()
    with sqlite3.connect(LEARNING_DB) as con:
        rows = con.execute(
            "SELECT LOWER(recipient) FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')"
        ).fetchall()
    return {r[0] for r in rows if r[0]}


def record_dispatch(recipient: str, subject: str, source_file: str, priority: str, mode: str, status: str):
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(LEARNING_DB) as con:
        con.execute(
            """
            INSERT INTO dispatched_pitches (ts_utc, recipient, subject, source_file, priority, mode, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(recipient) DO UPDATE SET ts_utc=excluded.ts_utc, status=excluded.status, mode=excluded.mode
            """,
            (now, recipient.lower(), subject[:240], source_file, priority, mode, status),
        )
        # Sync outreach_log if matching email/recipient column exists
        if status == "SENT":
            try:
                cols = [r[1] for r in con.execute("PRAGMA table_info(outreach_log)").fetchall()]
                email_col = next((c for c in ("email", "recipient", "prospect_email", "to_email") if c in cols), None)
                if email_col and "status" in cols:
                    con.execute(
                        f"UPDATE outreach_log SET status='SENT' WHERE LOWER({email_col})=?",
                        (recipient.lower(),),
                    )
            except Exception:
                pass


def parse_pitch_file(fp: str):
    txt = clean_text(open(fp, encoding="utf-8-sig", errors="replace").read())
    m_to = re.search(r"^TO:\s*(.+)$", txt, flags=re.M | re.I)
    m_sub = re.search(r"^SUBJECT:\s*(.+)$", txt, flags=re.M | re.I)
    if not m_to or not m_sub:
        return None
    to_addr = m_to.group(1).strip()
    subject = m_sub.group(1).strip()
    body = re.sub(r"^TO:.*\n?", "", txt, count=1, flags=re.I)
    body = re.sub(r"^SUBJECT:.*\n?", "", body, count=1, flags=re.I).strip()
    if "unsubscribe" not in body.lower() and "opt out" not in body.lower():
        body += "\n\n---\nOracle Systems LLC | Oxford, NY | Reply 'STOP' anytime to opt out."
    return {
        "recipient": to_addr,
        "subject": subject,
        "body": body,
        "source_file": os.path.basename(fp),
        "priority": "QUEUED_B2B",
    }


def collect_candidates(include_self: bool = False) -> list:
    sent = already_sent_recipients()
    items = []
    seen = set()

    # Priority 1: Warm Replied CRM Prospects
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            replied = con.execute(
                "SELECT company, email FROM prospects WHERE UPPER(stage)='REPLIED'"
            ).fetchall()
        for company, email in replied:
            em = (email or "").strip()
            if not em or "@" not in em:
                continue
            if not include_self and em.lower() in SELF_EMAILS:
                continue
            if em.lower() in sent or em.lower() in seen:
                continue
            seen.add(em.lower())
            co = (company or "your team").strip()
            items.append({
                "recipient": em,
                "subject": f"Quick follow-up + live studio catalog link for {co}",
                "body": (
                    f"Hi {co} team,\n\n"
                    "Thanks for connecting earlier. Our permanent 24/7 Oracle Systems LLC storefront is live with "
                    "instant Stripe activation and automated onboarding, including our Studio-Grade 4K 4D-10D "
                    "Geometric VFX & Reels Pack and custom AI production workflows:\n"
                    f"{RENDER_CATALOG}\n\n"
                    "Reply with your preferred slot for a 10-minute walkthrough, or activate directly from the link above.\n\n"
                    "Best,\nThomas Toomer II\nFounder, Oracle Systems LLC\nToomer1980@gmail.com\n\n"
                    "---\nOracle Systems LLC | Oxford, NY | Reply 'STOP' anytime to opt out."
                ),
                "source_file": "CRM_WARM_REPLY",
                "priority": "WARM_REPLY",
            })

    # Priority 2: Queued 30 Autonomous B2B Pitches
    for fp in sorted(glob.glob(os.path.join(PITCH_DIR, "*"))):
        if not os.path.isfile(fp):
            continue
        parsed = parse_pitch_file(fp)
        if not parsed:
            continue
        em_low = parsed["recipient"].lower()
        if not include_self and em_low in SELF_EMAILS:
            continue
        if em_low in sent or em_low in seen:
            continue
        seen.add(em_low)
        items.append(parsed)

    return items


def send_smtp_gmail(sender: str, app_pass: str, item: dict):
    msg = EmailMessage()
    msg["From"] = f"Thomas Toomer II <{sender}>"
    msg["To"] = item["recipient"]
    msg["Subject"] = item["subject"]
    msg["Reply-To"] = sender
    msg.set_content(item["body"])
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx, timeout=20) as srv:
        srv.login(sender, app_pass)
        srv.send_message(msg)


def main():
    ap = argparse.ArgumentParser(description="Oracle Systems LLC Throttled B2B Outreach Dispatcher")
    ap.add_argument("--limit", type=int, default=5, help="Max emails per run (default 5)")
    ap.add_argument("--send", action="store_true", help="Actually dispatch via Gmail SMTP (requires app password)")
    ap.add_argument("--include-self", action="store_true", help="Include internal test address")
    args = ap.parse_args()

    env = load_env_map()
    sender = env.get("SMTP_USER") or env.get("GMAIL_USER") or "Toomer1980@gmail.com"
    app_pass = (
        env.get("GMAIL_APP_PASSWORD")
        or env.get("SMTP_PASS")
        or env.get("SMTP_PASSWORD")
        or env.get("EMAIL_APP_PASSWORD")
        or ""
    ).replace(" ", "")
    has_whsec = bool(env.get("STRIPE_WEBHOOK_SECRET"))

    ensure_dispatch_table()
    candidates = collect_candidates(include_self=args.include_self)[: max(1, args.limit)]

    print("============================================================")
    print(" ORACLE SYSTEMS LLC // AUTONOMOUS OUTREACH DISPATCHER v1.0")
    print(f" Mode       : {'LIVE SMTP SEND' if (args.send and app_pass) else 'DRY-RUN / BUNDLE EXPORT'}")
    print(f" Sender     : {sender} | SMTP App Key: {'CONFIGURED' if app_pass else 'NOT SET'}")
    print(f" Webhook Key: {'CONFIGURED' if has_whsec else 'NOT SET IN LOCAL .ENV'}")
    print(f" Batch Size : {len(candidates)} prospect(s) queued for this run")
    print("============================================================")

    # Always write a clean copy-pasteable daily bundle as fallback / audit trail
    os.makedirs(os.path.dirname(READY_BUNDLE), exist_ok=True)
    bundle_blocks = []
    sent_ok = 0

    for idx, item in enumerate(candidates, 1):
        print(f"  {idx}. [{item['priority']}] {item['recipient']} | {item['subject'][:65]}")
        bundle_blocks.append(
            f"=== #{idx} [{item['priority']}] ({item['source_file']}) ===\n"
            f"TO: {item['recipient']}\nSUBJECT: {item['subject']}\n\n{item['body']}\n"
        )
        if args.send and app_pass:
            try:
                send_smtp_gmail(sender, app_pass, item)
                record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], "SMTP", "SENT")
                sent_ok += 1
                print(f"     -> [SENT] Delivered via smtp.gmail.com")
            except Exception as ex:
                record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], "SMTP", f"ERR:{str(ex)[:60]}")
                print(f"     -> [ERR] {ex}")

    with open(READY_BUNDLE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n\n".join(bundle_blocks))

    print(f"\n[OK] Exported today's ready batch -> {READY_BUNDLE}")
    if args.send and not app_pass:
        print("[ACTION] Set GMAIL_APP_PASSWORD in C:\\Users\\toome\\LocalAI_Core\\.env to enable 100% hands-free SMTP dispatch.")
    elif args.send:
        print(f"[OK] Live dispatch complete: {sent_ok}/{len(candidates)} sent.")


if __name__ == "__main__":
    main()