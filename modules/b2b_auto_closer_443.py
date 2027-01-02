# === SOVEREIGN_OOO_GUARD_V2 ===
_OOO_TRIGGERS = ('automatic response','auto-reply','autoreply','out of office','traveling today','slower to respond','thank you for reaching out','high volume of project inquiries','+noreply','noreply')
def _permanent_checkout_url(sku='fullstorefront'):
    return f'https://sovereigncore-gateway.onrender.com/catalog?sku={sku}&src=b2b_autoclose'
# === END_SOVEREIGN_OOO_GUARD_V2 ===
import base64
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
STATE_FP = os.path.join(ROOT, "data", "b2b_autoclosed_state.json")
OLLAMA_BASE = "http://127.0.0.1:11434"
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
OWNER_EMAIL = "Toomer1980@gmail.com"
CATALOG_BASE = "https://sovereigncore-gateway.onrender.com/catalog?cat=core&src=b2b_autoclose"


def refresh_google(fp: str) -> Credentials:
    td = json.load(open(fp, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        json.dump(td, open(fp, "w", encoding="utf-8", newline="\n"), indent=2)
    return c


def create_live_checkout_link(buyer_email: str, sku: str = "fullstorefront") -> str:
    for base in ("http://127.0.0.1:8010", "https://sovereigncore-gateway.onrender.com"):
        try:
            r = requests.post(base + "/api/streams/checkout", json={"sku": sku, "email": buyer_email, "source": "b2b_autoclose"}, timeout=18)
            j = r.json()
            if r.status_code == 200 and j.get("checkout_url"):
                return j["checkout_url"]
        except Exception:
            continue
    return CATALOG_BASE


def upload_unlisted_sample(company: str, mp4_path: str) -> str:
    if not os.path.exists(mp4_path) or not os.path.exists(YT_TOK):
        return ""
    try:
        creds = refresh_google(YT_TOK)
        cid = ((requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "id", "mine": "true"},
                             headers={"Authorization": f"Bearer {creds.token}"}, timeout=15).json().get("items") or [{}])[0]).get("id")
        if cid != PRIMARY_CH:
            return ""
        yt = build("youtube", "v3", credentials=creds)
        body = {
            "snippet": {"title": f"{company} // Custom 4D Polytope VFX Preview (Oracle Systems LLC)",
                        "description": f"Private 4D/5D VFX preview for {company}.\nLive Portal: {CATALOG_BASE}", "categoryId": "22"},
            "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False},
        }
        req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(mp4_path, mimetype="video/mp4", resumable=True))
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        return f"https://youtu.be/{resp['id']}"
    except Exception:
        return ""


def send_gmail_443(tok: str, to_addr: str, subject: str, body: str, thread_id: str = "") -> str:
    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = to_addr
    msg["Subject"] = subject
    payload = {"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")}
    if thread_id:
        payload["threadId"] = thread_id
    r = requests.post("https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}, json=payload, timeout=20)
    return r.json().get("id", "") if r.status_code == 200 else ""


def main():
    live = "--live" in sys.argv
    if not os.path.exists(CRM_DB) or not os.path.exists(GM_TOK):
        print("[B2B AUTO-CLOSER] CRM DB or Gmail token missing.")
        return
    with sqlite3.connect(CRM_DB) as con:
        rows = con.execute("SELECT id, company, email FROM prospects WHERE email LIKE '%@%' AND UPPER(stage) != 'DO_NOT_CONTACT'").fetchall()
    by_email = {r[2].lower(): (r[0], r[1]) for r in rows}
    by_domain = {r[2].split("@")[-1].lower(): (r[0], r[1]) for r in rows if "@" in r[2]}

    tok = refresh_google(GM_TOK).token
    hdrs = {"Authorization": f"Bearer {tok}"}
    msgs = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/messages",
                        params={"q": "newer_than:7d -from:me", "maxResults": 35}, headers=hdrs, timeout=15).json().get("messages") or []

    seen = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    closed_sent, matched = 0, 0

    for m in msgs:
        mid = m["id"]
        if mid in seen:
            continue
        det = requests.get(f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{mid}",
                           params={"format": "metadata", "metadataHeaders": ["From", "Subject"]}, headers=hdrs, timeout=15).json()
        hmap = {h["name"].lower(): h["value"] for h in (det.get("payload") or {}).get("headers", [])}
        frm, subj, snip, tid = hmap.get("from", ""), hmap.get("subject", "4D/5D VFX Pipeline"), det.get("snippet", ""), det.get("threadId", "")
        em_m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", frm)
        if not em_m:
            continue
        em = em_m.group(0).lower()
        if em in ("toomer1980@gmail.com", "ttoomer1027@gmail.com"):
            continue
        match = by_email.get(em) or by_domain.get(em.split("@")[-1])
        if not match:
            continue

        matched += 1
        pid, company = match
        safe_co = re.sub(r"[^A-Za-z0-9]+", "_", company).strip("_")
        now_iso = datetime.now(timezone.utc).isoformat()
        sl = (subj + " " + snip).lower()

        if re.search(r"\b(stop|unsubscribe|opt[- ]?out|remove me|do not contact|not interested|no thanks)\b", sl):
            with sqlite3.connect(CRM_DB) as con:
                con.execute("UPDATE prospects SET stage='DO_NOT_CONTACT', updated_utc=? WHERE id=?", (now_iso, pid))
            seen[mid] = {"company": company, "email": em, "intent": "UNSUBSCRIBE", "ts_utc": now_iso}
            continue
        if any(k in sl for k in ("out of office", "out of the office", "automatic reply", "automatic response", "thanks for reaching out", "be in touch as soon as we can", "noreply", "no-reply", "auto-reply", "vacation", "traveling today", "slower to respond", "up in the air", "away from my desk", "limited access to email", "thank you for reaching out", "will review the email", "get back to you shortly", "delivery status notification")):
            seen[mid] = {"company": company, "email": em, "intent": "OOO_AUTO", "ts_utc": now_iso}
            continue

        sample_url = ""
        if live and any(k in sl for k in ("sample", "demo", "reel", "preview")):
            try:
                subprocess.run([sys.executable, os.path.join(ROOT, "modules", "render_agency_sample.py"), company], cwd=ROOT, timeout=60)
                sample_url = upload_unlisted_sample(company, os.path.join(ROOT, "deliverables", "agency_samples", f"Sample_{safe_co}_1080p.mp4"))
            except Exception:
                pass

        checkout_url = create_live_checkout_link(em) if live else CATALOG_BASE
        body = (
            f"Hi {company} team,\n\n"
            + (f"I rendered your custom 15-second 4D polytope sample reel here: {sample_url}\n\n" if sample_url else "")
            + "Our Turnkey 4D/5D Creator & VFX Stack ($1,500) delivers native 4K 60fps assets and the full automated pipeline ready for client reels. "
            + f"Lock in immediate onboarding via direct Stripe checkout here:\n{checkout_url}\n\n"
            + f"Or start with a single $49 visual pack at {CATALOG_BASE}.\n\nBest,\nThomas Toomer\nFounder, Oracle Systems LLC"
        )
        reply_subj = subj if subj.lower().startswith("re:") else f"Re: {subj}"
        sent_id = ""
        if live:
            sent_id = send_gmail_443(tok, em, reply_subj, body, thread_id=tid)
            if sent_id:
                closed_sent += 1
                with sqlite3.connect(CRM_DB) as con:
                    con.execute("UPDATE prospects SET stage='PROPOSAL_SENT', last_contacted_utc=?, updated_utc=? WHERE id=?", (now_iso, now_iso, pid))
                send_gmail_443(tok, OWNER_EMAIL, f"[AUTO-CLOSER SENT] {company}", f"Sent closing reply to {em}\nSample: {sample_url or 'N/A'}\nCheckout: {checkout_url}\n\n{body}")
        seen[mid] = {"company": company, "email": em, "sent_id": sent_id, "sample_url": sample_url, "ts_utc": now_iso}

    json.dump(seen, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[B2B AUTO-CLOSER] Mode={'LIVE' if live else 'DRY-RUN'} | ActiveCRM={len(rows)} | Scanned7d={len(msgs)} | MatchedNew={matched} | AutoClosedSent={closed_sent}")


if __name__ == "__main__":
    main()