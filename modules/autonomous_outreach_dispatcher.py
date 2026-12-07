import argparse
import base64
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
import requests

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


def get_gmail_oauth_token():
    """Auto-discover and refresh a Google OAuth token with gmail.send/modify/compose scope (HTTPS 443)."""
    search_roots = [ROOT, r"C:\Users\toome\LocalAI_Core"]
    for base in search_roots:
        if not os.path.exists(base):
            continue
        for fp in glob.glob(os.path.join(base, "**", "*token*.json"), recursive=True):
            if "node_modules" in fp.lower():
                continue
            try:
                tok = json.load(open(fp, encoding="utf-8-sig", errors="replace"))
            except Exception:
                continue
            if not isinstance(tok, dict) or not (tok.get("refresh_token") or tok.get("token") or tok.get("access_token")):
                continue
            scopes = tok.get("scopes") or tok.get("scope") or []
            if isinstance(scopes, str):
                scopes = scopes.split()
            has_gmail_send = any(
                s in ("https://www.googleapis.com/auth/gmail.send", "https://www.googleapis.com/auth/gmail.modify", "https://mail.google.com/")
                for s in scopes
            )
            if not has_gmail_send:
                continue
            access_token = tok.get("token") or tok.get("access_token")
            if tok.get("refresh_token") and tok.get("client_id") and tok.get("client_secret"):
                try:
                    rr = requests.post(
                        tok.get("token_uri") or "https://oauth2.googleapis.com/token",
                        data={
                            "client_id": tok["client_id"],
                            "client_secret": tok["client_secret"],
                            "refresh_token": tok["refresh_token"],
                            "grant_type": "refresh_token",
                        },
                        timeout=15,
                    )
                    if rr.status_code == 200 and rr.json().get("access_token"):
                        access_token = rr.json()["access_token"]
                        tok["token"] = access_token
                        with open(fp, "w", encoding="utf-8", newline="\n") as wf:
                            json.dump(tok, wf, indent=2)
                except Exception:
                    pass
            if access_token:
                return access_token, fp
    return None, None


def send_via_gmail_api(access_token: str, msg: EmailMessage):
    raw_b64 = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
        json={"raw": raw_b64},
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Gmail API HTTP {r.status_code}: {r.text[:180]}")
    return r.json().get("id", "ok")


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
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                source_file TEXT NOT NULL,
                priority TEXT NOT NULL,
                mode TEXT NOT NULL,
                status TEXT NOT NULL,
                UNIQUE(recipient, source_file)
            )
            """
        )


def already_sent_recipients() -> set:
    ensure_dispatch_table()
    with sqlite3.connect(LEARNING_DB) as con:
        rows = con.execute("SELECT LOWER(recipient), source_file FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchall()
    return {(r[0], r[1]) for r in rows if r[0]}


def record_dispatch(recipient: str, subject: str, source_file: str, priority: str, mode: str, status: str):
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(LEARNING_DB) as con:
        con.execute(
            """
            INSERT INTO dispatched_pitches (ts_utc, recipient, subject, source_file, priority, mode, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(recipient, source_file) DO UPDATE SET ts_utc=excluded.ts_utc, status=excluded.status, mode=excluded.mode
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
            if (not include_self and em.lower() in SELF_EMAILS) or (em.lower(), "CRM_WARM_REPLY") in sent or em.lower() in seen:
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
        if (not include_self and em_low in SELF_EMAILS) or (em_low, parsed["source_file"]) in sent or em_low in seen:
            continue
        seen.add(em_low)
        items.append(parsed)
    return items


def open_smtp_connection(sender: str, app_pass: str):
    ctx = ssl.create_default_context()
    last_err = ""
    try:
        srv = smtplib.SMTP("smtp.gmail.com", 587, timeout=15)
        srv.ehlo()
        srv.starttls(context=ctx)
        srv.ehlo()
        srv.login(sender, app_pass)
        return srv, "STARTTLS:587"
    except Exception as ex587:
        last_err = f"587({ex587})"
    try:
        srv = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx, timeout=15)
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
    tracked = {r[0] if isinstance(r, tuple) else r for r in already_sent_recipients()}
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
    ap = argparse.ArgumentParser(description="Oracle Systems LLC Throttled B2B Outreach Dispatcher v1.3")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--check-replies", action="store_true")
    ap.add_argument("--test-auth", action="store_true")
    ap.add_argument("--set-app-password", type=str, default="", help="Save a 16-char Gmail App Password non-interactively")
    ap.add_argument("--include-self", action="store_true")
    args = ap.parse_args()

    if args.set_app_password:
        clean_p = re.sub(r"\s+", "", args.set_app_password)
        for ef in (r"C:\Users\toome\LocalAI_Core\.env", os.path.join(ROOT, ".env")):
            lines = []
            if os.path.exists(ef):
                lines = [ln for ln in open(ef, encoding="utf-8-sig", errors="replace").read().splitlines()
                         if not re.match(r"^\s*(GMAIL_APP_PASSWORD|SMTP_PASS|SMTP_PASSWORD|EMAIL_APP_PASSWORD)\s*=", ln)]
            lines.append(f"GMAIL_APP_PASSWORD={clean_p}")
            os.makedirs(os.path.dirname(ef), exist_ok=True)
            with open(ef, "w", encoding="utf-8", newline="\n") as wf:
                wf.write("\n".join(lines) + "\n")
        print(f"[OK] Saved GMAIL_APP_PASSWORD ({len(clean_p)} chars) to both .env files.")

    sender, app_pass, key_name, key_src = resolve_mail_creds()
    oauth_tok, oauth_fp = get_gmail_oauth_token()
    ensure_dispatch_table()

    if args.test_auth:
        print(f"[AUTH TEST] Sender={sender} | OAuth443={'YES (' + oauth_fp + ')' if oauth_tok else 'NONE'} | SMTPKey={key_name} ({len(app_pass)} chars)")
        if oauth_tok:
            r = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/profile", headers={"Authorization": f"Bearer {oauth_tok}"}, timeout=15)
            if r.status_code == 200:
                print(f"[PASS] Gmail HTTPS 443 OAuth verified for {r.json().get('emailAddress')}!")
                raise SystemExit(0)
            print(f"[WARN] OAuth profile HTTP {r.status_code}: {r.text[:140]}")
        if app_pass:
            try:
                srv, transport = open_smtp_connection(sender, app_pass)
                srv.quit()
                print(f"[PASS] Gmail SMTP ({transport}) verified!")
                raise SystemExit(0)
            except Exception as ex:
                print(f"[FAIL] {ex}")
        raise SystemExit(1)

    if args.check_replies:
        if not app_pass:
            print("[ERR] Gmail App Password not set for IMAP.")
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
    transport_label = "GMAIL_API_HTTPS_443" if oauth_tok else ("SMTP_587_465" if app_pass else "NONE")
    print("============================================================")
    print(" ORACLE SYSTEMS LLC // AUTONOMOUS OUTREACH DISPATCHER v1.3")
    print(f" Mode       : {'LIVE SEND (' + transport_label + ')' if (args.send and (oauth_tok or app_pass)) else 'DRY-RUN / BUNDLE EXPORT'}")
    print(f" Sender     : {sender} | Batch Size: {len(candidates)}")
    print("============================================================")

    os.makedirs(os.path.dirname(READY_BUNDLE), exist_ok=True)
    bundle_blocks, sent_ok = [], 0
    srv, smtp_transport = None, None
    if args.send and not oauth_tok and app_pass:
        try:
            srv, smtp_transport = open_smtp_connection(sender, app_pass)
            print(f"[OK] Authenticated to Gmail via {smtp_transport}")
        except Exception as ex:
            print(f"[AUTH ERROR] {ex}")

    try:
        for idx, item in enumerate(candidates, 1):
            print(f"  {idx}. [{item['priority']}] {item['recipient']} | {item['subject'][:65]}")
            bundle_blocks.append(
                f"=== #{idx} [{item['priority']}] ({item['source_file']}) ===\n"
                f"TO: {item['recipient']}\nSUBJECT: {item['subject']}\n\n{item['body']}\n"
            )
            if args.send and oauth_tok:
                try:
                    mid = send_via_gmail_api(oauth_tok, build_email_msg(sender, item))
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], "GMAIL_API:443", "SENT")
                    sent_ok += 1
                    print(f"     -> [SENT] Delivered via HTTPS 443 Gmail API (id={mid})")
                except Exception as ex:
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], "GMAIL_API:443", f"ERR:{str(ex)[:60]}")
                    print(f"     -> [ERR] {ex}")
            elif srv is not None:
                try:
                    srv.send_message(build_email_msg(sender, item))
                    record_dispatch(item["recipient"], item["subject"], item["source_file"], item["priority"], f"SMTP:{smtp_transport}", "SENT")
                    sent_ok += 1
                    print(f"     -> [SENT] Delivered via {smtp_transport}")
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