import base64
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
CAT_FP = os.path.join(ROOT, "config", "master_catalog_public.json")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
DRAFT_TXT = os.path.join(ROOT, "deliverables", "motionvillee_reply_draft.txt")


def get_token():
    td = json.load(open(GM_TOK, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        with open(GM_TOK, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return creds.token


def find_studio_sku():
    sku, name, price = "animation_studio_4d_pack", "Studio-Grade 4K 4D-10D Geometric VFX & Reels Pack", 499
    if os.path.exists(CAT_FP):
        streams = json.load(open(CAT_FP, encoding="utf-8-sig")).get("streams") or []
        for s in streams:
            sk = str(s.get("sku", "")).lower()
            if sk == "animation_studio_4d_pack":
                return s.get("sku") or sku, s.get("name") or name, s.get("price_usd") or s.get("price") or price
    return sku, name, price


def find_existing_draft(hdrs, thread_id):
    r = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/drafts", params={"maxResults": 25}, headers=hdrs, timeout=15)
    if r.status_code != 200:
        return ""
    for d in (r.json().get("drafts") or []):
        if (d.get("message") or {}).get("threadId") == thread_id:
            return d.get("id", "")
    return ""


def main():
    tok = get_token()
    hdrs = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

    r = requests.get(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages",
        params={"q": "from:motionvillee.com", "maxResults": 5},
        headers=hdrs,
        timeout=20,
    ).json()
    msgs = r.get("messages") or []
    if not msgs:
        print("[WARN] No message from motionvillee.com found.")
        return

    full = requests.get(
        f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{msgs[0]['id']}",
        params={"format": "full"},
        headers=hdrs,
        timeout=20,
    ).json()
    thread_id = full.get("threadId", "")
    hm = {h["name"].lower(): h["value"] for h in (full.get("payload") or {}).get("headers", [])}
    sender = hm.get("reply-to") or hm.get("from") or "hello@motionvillee.com"
    subj = hm.get("subject") or "Turnkey Studio-Grade 4K 4D-10D Geometric VFX & Reels Pack"
    msg_id_hdr = hm.get("message-id", "")

    sku, pack_name, price = find_studio_sku()
    catalog_url = f"https://sovereigncore-gateway.onrender.com/catalog?sku={sku}&src=b2b_motionvillee"
    yt_sample = "https://youtu.be/AgTOPUkW_qM"

    reply_subj = subj if subj.lower().startswith("re:") else f"Re: {subj}"
    reply_body = (
        "Hi Motionvillee producers,\n\n"
        "Adding our live 4K sample link directly to this thread so it is ready when your team reviews:\n"
        f"- 4K UHD Procedural VFX Sample: {yt_sample}\n"
        f"- {pack_name} (${price}, instant commercial-rights delivery): {catalog_url}\n\n"
        "Happy to render a free 15-second custom test clip in any client palette (just send 2 hex codes).\n\n"
        "Best,\n"
        "Thomas Toomer\n"
        "Oracle Systems\n"
    )

    os.makedirs(os.path.dirname(DRAFT_TXT), exist_ok=True)
    with open(DRAFT_TXT, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"To: {sender}\nSubject: {reply_subj}\n\n{reply_body}")

    mime = MIMEText(reply_body, "plain", "utf-8")
    mime["To"] = sender
    mime["Subject"] = reply_subj
    if msg_id_hdr:
        mime["In-Reply-To"] = msg_id_hdr
        mime["References"] = msg_id_hdr
    raw_b64 = base64.urlsafe_b64encode(mime.as_bytes()).decode("ascii")

    if "--send-live" in sys.argv:
        sr = requests.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers=hdrs,
            json={"raw": raw_b64, "threadId": thread_id},
            timeout=20,
        )
        if sr.status_code == 200:
            print(f"[SENT LIVE] Tailored ticket note delivered to {sender} (id={sr.json().get('id')})")
            if os.path.exists(CRM_DB):
                with sqlite3.connect(CRM_DB) as con:
                    con.execute(
                        "UPDATE prospects SET updated_utc=? WHERE LOWER(email) LIKE '%motionvillee.com%'",
                        (datetime.now(timezone.utc).isoformat(),),
                    )
        else:
            print(f"[FAIL SEND] HTTP {sr.status_code}: {sr.text[:160]}")
    else:
        existing_id = find_existing_draft(hdrs, thread_id)
        if existing_id:
            dr = requests.put(
                f"https://gmail.googleapis.com/gmail/v1/users/me/drafts/{existing_id}",
                headers=hdrs,
                json={"id": existing_id, "message": {"raw": raw_b64, "threadId": thread_id}},
                timeout=20,
            )
            action = "UPDATED IN-PLACE"
        else:
            dr = requests.post(
                "https://gmail.googleapis.com/gmail/v1/users/me/drafts",
                headers=hdrs,
                json={"message": {"raw": raw_b64, "threadId": thread_id}},
                timeout=20,
            )
            action = "CREATED"
        if dr.status_code == 200:
            print(f"[MOTIONVILLEE DRAFT {action}] draft_id={dr.json().get('id')} | Hold 48h for human reply, or run --send-live now.")
        else:
            print(f"[WARN DRAFT] HTTP {dr.status_code}: {dr.text[:160]}")


if __name__ == "__main__":
    main()
