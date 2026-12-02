import argparse
import email
import glob
import imaplib
import json
import os
import re
import smtplib
import sqlite3
import ssl
from datetime import datetime, timedelta, timezone
from email.header import decode_header
from email.message import EmailMessage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
READY_BUNDLE = os.path.join(ROOT, "deliverables", "ready_to_send_today.txt")
REPLIES_REPORT = os.path.join(ROOT, "reports", "inbox_replies_latest.json")
LEARNING_DB = os.path.join(ROOT, "data", "stream_learning_engine.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
RENDER_CATALOG = "https://sovereigncore-gateway.onrender.com/catalog"
SELF_EMAILS = {"toomer1980@gmail.com"}


def load_env_map() -> tuple:
    env = {}
    sources = {}
    for fp in (os.path.join(ROOT, ".env"), r"C:\Users\toome\LocalAI_Core\.env"):
        if not os.path.exists(fp):
            continue
        for raw in open(fp, encoding="utf-8-sig", errors="replace"):
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and v and "xxxx" not in v.lower():
                env[k] = v
                sources[k] = fp
    for k, v in os.environ.items():
        if k not in env and v:
            env[k] = v
            sources[k] = "os.environ"
    return env, sources


def resolve_mail_creds():
    env, sources = load_env_map()
    sender = env.get("SMTP_USER") or env.get("GMAIL_USER") or "Toomer1980@gmail.com"
    for key_name in ("GMAIL_APP_PASSWORD", "SMTP_PASS", "SMTP_PASSWORD", "EMAIL_APP_PASSWORD"):
        raw_val = env.get(key_name, "")
        cleaned = re.sub(r"\s+", "", raw_val)
        if cleaned and "xxxx" not in cleaned.lower():
            return sender, cleaned, key_name, sources.get(key_name, "unknown")
    return sender, "", None, None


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


def record_dispatch(recipient: str, subject: str, source_file: str, priority: str, mode: str, status: str, sku_hint: str = ""):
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
        if status == "SENT":
            try:
                cols = [r[1] for r in con.execute("PRAGMA table_info(outreach_log)").fetchall()]
                email_col = next((c for c in ("email", "recipient", "prospect_email", "to_email") if c in cols), None)
                if email_col and "status" in cols:
                    con.execute(f"UPDATE outreach_log SET status='SENT' WHERE LOWER({email_col})=?", (recipient.lower(),))
            except Exception:
                pass
            try:
                sku_match = sku_hint
                if not sku_match:
                    row = con.execute(
                        "SELECT sku FROM stream_bandit WHERE sku LIKE '%vfx%' OR sku LIKE '%reels%' OR sku LIKE '%agency%' ORDER BY last_score DESC LIMIT 1"
                    ).fetchone()
                    sku_match = row[0] if row else None
                if sku_match:
                    con.execute("UPDATE stream_bandit SET pitches_sent = COALESCE(pitches_sent, 0) + 1 WHERE sku=?", (sku_match,))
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

    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            replied = con.execute("SELECT company, email FROM prospects WHERE UPPER(stage)='REPLIED'").fetchall()
        for company, email_addr in replied:
            em = (email_addr or "").strip()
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


def open_smtp_connection(sender: str, app_pass: str):
    ctx = ssl.create_default_context()
    last_err = None
    # Primary: Port 587 STARTTLS (more reliable on Windows/ISP firewalls)
    try:
        srv = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)
        srv.ehlo()
        srv.starttls(context=ctx)
        srv.ehlo()
        srv.login(sender, app_pass)
        return srv, "STARTTLS:587"
    except Exception as ex587:
        last_err = f"587({ex587})"
    # Fallback: Port 465 SSL
    try:
        srv = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx, timeout=20)
        srv.login(sender, app_pass)
        return srv, "SSL:465"
    except Exception as ex465:
        raise RuntimeError(f"SMTP auth/connect failed: {last_err} | 465({ex465})")


def build_email_msg(sender: str, item: dict) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"Thomas Toomer II <{sender}>"
    msg["To"] = item["recipient"]
    msg["Subject"] = item["subject"]
    msg["Reply-To"] = sender
    msg.set_content(item["body"])
    return msg


def _decode_hdr(val: str) -> str:
    if not val:
        return ""
    parts = decode_header(val)
    out = []
    for text, enc in parts:
        if isinstance(text, bytes):
            out.append(text.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(str(text))
    return "".join(out)


def check_imap_replies(sender: str, app_pass: str) -> dict:
    tracked = set(already_sent_recipients())
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            for (em,) in con.execute("SELECT LOWER(email) FROM prospects WHERE email IS NOT NULL").fetchall():
                if em and em not in SELF_EMAILS:
                    tracked.add(em.strip())

    found = []
    since_str = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%d-%b-%Y")
    mail = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=20)
    try:
        mail.login(sender, app_pass)
        mail.select("INBOX", readonly=True)
        typ, data = mail.search(None, f'(SINCE "{since_str}")')
        ids = (data[0] or b"").split()[-80:] if typ == "OK" and data else []
        for mid in reversed(ids):
            t2, msg_data = mail.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if t2 != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue
            hdr = email.message_from_bytes(msg_data[0][1])
            frm = _decode_hdr(hdr.get("From", ""))
            sub = _decode_hdr(hdr.get("Subject", ""))
            dt = _decode_hdr(hdr.get("Date", ""))
            m_addr = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", frm)
            addr = m_addr.group(1).lower() if m_addr else ""
            if addr and addr in tracked:
                found.append({"from": addr, "subject": sub[:160], "date": dt})
                if os.path.exists(CRM_DB):
                    with sqlite3.connect(CRM_DB) as con:
                        con.execute("UPDATE prospects SET stage='REPLIED' WHERE LOWER(email)=?", (addr,))
    finally:
        try:
            mail.logout()
        except Exception:
            pass

    report = {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "tracked_prospects": len(tracked),
        "matched_replies_14d": len(found),
        "replies": found,
    }
    os.makedirs(os.path.dirname(REPLIES_REPORT), exist_ok=True)
    with open(REPLIES_REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser(description="Oracle Systems LLC Throttled B2B Outreach Dispatcher v1.2")
    ap.add_argument("--limit", type=int, default=5, help="Max emails per run (default 5)")
    ap.add_argument("--send", action="store_true", help="Dispatch live via Gmail SMTP")
    ap.add_argument("--check-replies", action="store_true", help="Scan Gmail IMAP inbox for prospect replies")
    ap.add_argument("--test-auth", action="store_true", help="Verify Gmail SMTP+IMAP login only")
    ap.add_argument("--include-self", action="store_true", help="Include internal test address")
    args = ap.parse_args()

    sender, app_pass, key_name, key_src = resolve_mail_creds()
    ensure_dispatch_table()

    if args.test_auth:
        print(f"[AUTH TEST] Sender={sender} | Key={key_name} ({len(app_pass)} chars) from {key_src}")
        if not app_pass:
            print("[FAIL] No Gmail App Password configured.")
            raise SystemExit(2)
        try:
            srv, transport = open_smtp_connection(sender, app_pass)
            srv.quit()
            print(f"[PASS] Gmail SMTP login succeeded via {transport}!")
            raise SystemExit(0)
        except Exception as ex:
            print(f"[FAIL] {ex}")
            raise SystemExit(1)

    if args.check_replies:
        if not app_pass:
            print("[ERR] Cannot scan IMAP replies: Gmail App Password not set.")
            return
        try:
            rep = check_imap_replies(sender, app_pass)
            print(f"[IMAP WATCHER] Tracked={rep['tracked_prospects']} | Matched Replies (14d)={rep['matched_replies_14d']}")
            for r in rep["replies"][:10]:
                print(f"   - {r['from']} | {r['subject']} ({r['date']})")
        except Exception as ex:
            print(f"[IMAP ERR] {ex}")
        return

    candidates = collect_candidates(include_self=args.include_self)[: max(1, args.limit)]

    print("============================================================")
    print(" ORACLE SYSTEMS LLC // AUTONOMOUS OUTREACH DISPATCHER v1.2")
    print(f" Mode       : {'LIVE SMTP SEND' if (args.send and app_pass) else 'DRY-RUN / BUNDLE EXPORT'}")
    print(f" Sender     : {sender} | Key={key_name or 'NONE'} ({len(app_pass)} chars)")
    print(f" Batch Size : {len(candidates)} prospect(s) queued for this run")
    print("============================================================")

    os.makedirs(os.path.dirname(READY_BUNDLE), exist_ok=True)
    bundle_blocks = []
    sent_ok = 0

    srv = None
    transport = None
    if args.send and app_pass:
        try:
            srv, transport = open_smtp_connection(sender, app_pass)
            print(f"[OK] Authenticated to Gmail via {transport}")
        except Exception as ex:
            print(f"[AUTH ERROR] {ex}")
            srv = None

    try:
        for idx, item in enumerate(candidates, 1):
            print(f"  {idx}. [{item['priority']}] {item['recipient']} | {item['subject'][:65]}")
            bundle_blocks.append(
                f"=== #{idx} [{item['priority']}] ({item['source_file']}) ===\n"
                f"TO: {item['recipient']}\nSUBJECT: {item['subject']}\n\n{item['body']}\n"
            )
            if srv is not None:
                try:
                    srv.send_message(build_email_msg(sender, item))
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], f"SMTP:{transport}", "SENT")
                    sent_ok += 1
                    print(f"     -> [SENT] Delivered via {transport}")
                except Exception as ex:
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], "SMTP", f"ERR:{str(ex)[:60]}")
                    print(f"     -> [ERR] {ex}")

$root = "C:\Users\toome\Desktop\SovereignCore"
Set-Location -Path $root
$utf8NoBom = New-Object System.Text.UTF8Encoding $false

# 1. Write complete autonomous_outreach_dispatcher.py v1.2 (STARTTLS 587 + SSL 465 failover + SMTP/IMAP auth test)
$dispatcherV12 = @'
import argparse
import email
import glob
import imaplib
import json
import os
import re
import smtplib
import sqlite3
import ssl
from datetime import datetime, timedelta, timezone
from email.header import decode_header
from email.message import EmailMessage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
READY_BUNDLE = os.path.join(ROOT, "deliverables", "ready_to_send_today.txt")
REPLIES_REPORT = os.path.join(ROOT, "reports", "inbox_replies_latest.json")
LEARNING_DB = os.path.join(ROOT, "data", "stream_learning_engine.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
RENDER_CATALOG = "https://sovereigncore-gateway.onrender.com/catalog"
SELF_EMAILS = {"toomer1980@gmail.com"}


def load_env_map():
    env, sources = {}, {}
    for fp in (r"C:\Users\toome\LocalAI_Core\.env", os.path.join(ROOT, ".env")):
        if not os.path.exists(fp):
            continue
        for raw in open(fp, encoding="utf-8-sig", errors="replace"):
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and v and "xxxx" not in v.lower():
                env[k] = v
                sources[k] = fp
    for k, v in os.environ.items():
        if k not in env and v:
            env[k], sources[k] = v, "os.environ"
    return env, sources


def resolve_mail_creds():
    env, sources = load_env_map()
    sender = env.get("SMTP_USER") or env.get("GMAIL_USER") or "Toomer1980@gmail.com"
    for key_name in ("GMAIL_APP_PASSWORD", "SMTP_PASS", "SMTP_PASSWORD", "EMAIL_APP_PASSWORD"):
        cleaned = re.sub(r"\s+", "", env.get(key_name, ""))
        if cleaned and "xxxx" not in cleaned.lower():
            return sender, cleaned, key_name, sources.get(key_name, "unknown")
    return sender, "", None, None


def clean_text(s: str) -> str:
    s = re.sub(r"https://[A-Za-z0-9-]+\.trycloudflare\.com", "https://sovereigncore-gateway.onrender.com", s)
    return s.replace("\u2014", "--").replace("\u00e2\u20ac\u201d", "--").replace("\u2019", "'").strip()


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
        if status == "SENT":
            try:
                cols = [r[1] for r in con.execute("PRAGMA table_info(outreach_log)").fetchall()]
                email_col = next((c for c in ("email", "recipient", "prospect_email", "to_email") if c in cols), None)
                if email_col and "status" in cols:
                    con.execute(f"UPDATE outreach_log SET status='SENT' WHERE LOWER({email_col})=?", (recipient.lower(),))
            except Exception:
                pass
            try:
                row = con.execute(
                    "SELECT sku FROM stream_bandit WHERE sku LIKE '%vfx%' OR sku LIKE '%reels%' OR sku LIKE '%agency%' ORDER BY last_score DESC LIMIT 1"
                ).fetchone()
                if row and row[0]:
                    con.execute("UPDATE stream_bandit SET pitches_sent = COALESCE(pitches_sent, 0) + 1 WHERE sku=?", (row[0],))
            except Exception:
                pass


def parse_pitch_file(fp: str):
    txt = clean_text(open(fp, encoding="utf-8-sig", errors="replace").read())
    m_to = re.search(r"^TO:\s*(.+)$", txt, flags=re.M | re.I)
    m_sub = re.search(r"^SUBJECT:\s*(.+)$", txt, flags=re.M | re.I)
    if not m_to or not m_sub:
        return None
    body = re.sub(r"^TO:.*\n?", "", txt, count=1, flags=re.I)
    body = re.sub(r"^SUBJECT:.*\n?", "", body, count=1, flags=re.I).strip()
    if "unsubscribe" not in body.lower() and "opt out" not in body.lower():
        body += "\n\n---\nOracle Systems LLC | Oxford, NY | Reply 'STOP' anytime to opt out."
    return {
        "recipient": m_to.group(1).strip(),
        "subject": m_sub.group(1).strip(),
        "body": body,
        "source_file": os.path.basename(fp),
        "priority": "QUEUED_B2B",
    }


def collect_candidates(include_self: bool = False) -> list:
    sent = already_sent_recipients()
    items, seen = [], set()

    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            replied = con.execute("SELECT company, email FROM prospects WHERE UPPER(stage)='REPLIED'").fetchall()
        for company, email_addr in replied:
            em = (email_addr or "").strip()
            if not em or "@" not in em:
                continue
            if (not include_self and em.lower() in SELF_EMAILS) or em.lower() in sent or em.lower() in seen:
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

    for fp in sorted(glob.glob(os.path.join(PITCH_DIR, "*"))):
        if not os.path.isfile(fp):
            continue
        parsed = parse_pitch_file(fp)
        if not parsed:
            continue
        em_low = parsed["recipient"].lower()
        if (not include_self and em_low in SELF_EMAILS) or em_low in sent or em_low in seen:
            continue
        seen.add(em_low)
        items.append(parsed)
    return items


def open_smtp_connection(sender: str, app_pass: str):
    ctx = ssl.create_default_context()
    last_err = ""
    try:
        srv = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)
        srv.ehlo()
        srv.starttls(context=ctx)
        srv.ehlo()
        srv.login(sender, app_pass)
        return srv, "STARTTLS:587"
    except Exception as ex587:
        last_err = f"587({ex587})"
    try:
        srv = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx, timeout=20)
        srv.login(sender, app_pass)
        return srv, "SSL:465"
    except Exception as ex465:
        raise RuntimeError(f"SMTP failed -> {last_err} | 465({ex465})")


def build_email_msg(sender: str, item: dict) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"Thomas Toomer II <{sender}>"
    msg["To"] = item["recipient"]
    msg["Subject"] = item["subject"]
    msg["Reply-To"] = sender
    msg.set_content(item["body"])
    return msg


def _decode_hdr(val: str) -> str:
    if not val:
        return ""
    out = []
    for text, enc in decode_header(val):
        out.append(text.decode(enc or "utf-8", errors="replace") if isinstance(text, bytes) else str(text))
    return "".join(out)


def check_imap_replies(sender: str, app_pass: str) -> dict:
    tracked = set(already_sent_recipients())
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            for (em,) in con.execute("SELECT LOWER(email) FROM prospects WHERE email IS NOT NULL").fetchall():
                if em and em not in SELF_EMAILS:
                    tracked.add(em.strip())

    found = []
    since_str = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%d-%b-%Y")
    mail = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=20)
    try:
        mail.login(sender, app_pass)
        mail.select("INBOX", readonly=True)
        typ, data = mail.search(None, f'(SINCE "{since_str}")')
        ids = (data[0] or b"").split()[-80:] if typ == "OK" and data else []
        for mid in reversed(ids):
            t2, msg_data = mail.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if t2 != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue
            hdr = email.message_from_bytes(msg_data[0][1])
            frm = _decode_hdr(hdr.get("From", ""))
            sub = _decode_hdr(hdr.get("Subject", ""))
            dt = _decode_hdr(hdr.get("Date", ""))
            m_addr = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", frm)
            addr = m_addr.group(1).lower() if m_addr else ""
            if addr and addr in tracked:
                found.append({"from": addr, "subject": sub[:160], "date": dt})
                if os.path.exists(CRM_DB):
                    with sqlite3.connect(CRM_DB) as con:
                        con.execute("UPDATE prospects SET stage='REPLIED' WHERE LOWER(email)=?", (addr,))
    finally:
        try:
            mail.logout()
        except Exception:
            pass

    report = {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "tracked_prospects": len(tracked),
        "matched_replies_14d": len(found),
        "replies": found,
    }
    os.makedirs(os.path.dirname(REPLIES_REPORT), exist_ok=True)
    with open(REPLIES_REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser(description="Oracle Systems LLC Throttled B2B Outreach Dispatcher v1.2")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--check-replies", action="store_true")
    ap.add_argument("--test-auth", action="store_true")
    ap.add_argument("--include-self", action="store_true")
    args = ap.parse_args()

    sender, app_pass, key_name, key_src = resolve_mail_creds()
    ensure_dispatch_table()

    if args.test_auth:
        print(f"[AUTH TEST] Sender={sender} | Key={key_name} ({len(app_pass)} chars) from {key_src}")
        if not app_pass:
            print("[FAIL] No Gmail App Password found.")
            raise SystemExit(2)
        try:
            srv, transport = open_smtp_connection(sender, app_pass)
            srv.quit()
            mail = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=20)
            mail.login(sender, app_pass)
            mail.logout()
            print(f"[PASS] Gmail SMTP ({transport}) + IMAP (993) verified!")
            raise SystemExit(0)
        except Exception as ex:
            print(f"[FAIL] {ex}")
            raise SystemExit(1)

    if args.check_replies:
        if not app_pass:
            print("[ERR] Gmail App Password not set.")
            return
        try:
            rep = check_imap_replies(sender, app_pass)
            print(f"[IMAP WATCHER] Tracked={rep['tracked_prospects']} | Matched Replies (14d)={rep['matched_replies_14d']}")
            for r in rep["replies"][:10]:
                print(f"   - {r['from']} | {r['subject']} ({r['date']})")
        except Exception as ex:
            print(f"[IMAP ERR] {ex}")
        return

    candidates = collect_candidates(include_self=args.include_self)[: max(1, args.limit)]
    print("============================================================")
    print(" ORACLE SYSTEMS LLC // AUTONOMOUS OUTREACH DISPATCHER v1.2")
    print(f" Mode       : {'LIVE SMTP SEND' if (args.send and app_pass) else 'DRY-RUN / BUNDLE EXPORT'}")
    print(f" Sender     : {sender} | Key={key_name or 'NONE'} ({len(app_pass)} chars)")
    print(f" Batch Size : {len(candidates)} prospect(s) queued for this run")
    print("============================================================")

    os.makedirs(os.path.dirname(READY_BUNDLE), exist_ok=True)
    bundle_blocks, sent_ok = [], 0
    srv, transport = None, None
    if args.send and app_pass:
        try:
            srv, transport = open_smtp_connection(sender, app_pass)
            print(f"[OK] Authenticated to Gmail via {transport}")
        except Exception as ex:
            print(f"[AUTH ERROR] {ex}")

    try:
        for idx, item in enumerate(candidates, 1):
            print(f"  {idx}. [{item['priority']}] {item['recipient']} | {item['subject'][:65]}")
            bundle_blocks.append(
                f"=== #{idx} [{item['priority']}] ({item['source_file']}) ===\n"
                f"TO: {item['recipient']}\nSUBJECT: {item['subject']}\n\n{item['body']}\n"
            )
            if srv is not None:
                try:
                    srv.send_message(build_email_msg(sender, item))
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], f"SMTP:{transport}", "SENT")
                    sent_ok += 1
                    print(f"     -> [SENT] Delivered via {transport}")
                except Exception as ex:
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], "SMTP", f"ERR:{str(ex)[:60]}")
                    print(f"     -> [ERR] {ex}")
    finally:
        if srv is not None:
            try:
                srv.quit()
            except Exception:
                pass

    with open(READY_BUNDLE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n\n".join(bundle_blocks))
    print(f"\n[OK] Exported ready batch -> {READY_BUNDLE}")
    if args.send:
        print(f"[OK] Live dispatch complete: {sent_ok}/{len(candidates)} sent.")


if __name__ == "__main__":
    main()