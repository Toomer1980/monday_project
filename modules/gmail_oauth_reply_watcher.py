import json
import os
import re
import sqlite3
from datetime import datetime, timezone
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FP = os.path.join(ROOT, "config", "gmail_token.json")
LEARNING_DB = os.path.join(ROOT, "data", "stream_learning_engine.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
REPLIES_REPORT = os.path.join(ROOT, "reports", "inbox_replies_latest.json")
SELF_EMAILS = {"toomer1980@gmail.com", "ttoomer1027@gmail.com"}


def get_access_token() -> str:
    data = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        token_uri=data.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        scopes=data.get("scopes"),
    )
    if not creds.valid or creds.expired:
        creds.refresh(Request())
        data["token"] = creds.token
        with open(TOKEN_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2)
    return creds.token


def load_tracked_emails() -> set:
    tracked = set()
    if os.path.exists(LEARNING_DB):
        with sqlite3.connect(LEARNING_DB) as con:
            try:
                for (em,) in con.execute("SELECT LOWER(recipient) FROM dispatched_pitches").fetchall():
                    if em and em not in SELF_EMAILS:
                        tracked.add(em.strip())
            except Exception:
                pass
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            try:
                for (em,) in con.execute("SELECT LOWER(email) FROM prospects WHERE email IS NOT NULL").fetchall():
                    if em and em not in SELF_EMAILS:
                        tracked.add(em.strip())
            except Exception:
                pass
    return tracked


def main():
    token = get_access_token()
    headers = {"Authorization": f"Bearer {token}"}
    tracked = load_tracked_emails()

    r = requests.get(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages",
        headers=headers,
        params={"q": "newer_than:14d in:inbox", "maxResults": 80},
        timeout=20,
    )
    r.raise_for_status()
    msgs = r.json().get("messages") or []

    found = []
    for m in msgs:
        mid = m.get("id")
        if not mid:
            continue
        mr = requests.get(
            f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{mid}",
            headers=headers,
            params={"format": "metadata", "metadataHeaders": ["From", "Subject", "Date"]},
            timeout=15,
        )
        if mr.status_code != 200:
            continue
        hdrs = {h["name"].lower(): h["value"] for h in (mr.json().get("payload", {}).get("headers") or [])}
        frm = hdrs.get("from", "")
        sub = hdrs.get("subject", "")
        dt = hdrs.get("date", "")
        match = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", frm)
        addr = match.group(1).lower() if match else ""
        if addr and addr in tracked:
            found.append({"from": addr, "subject": sub[:160], "date": dt})
            if os.path.exists(CRM_DB):
                with sqlite3.connect(CRM_DB) as con:
                    con.execute("UPDATE prospects SET stage='REPLIED' WHERE LOWER(email)=?", (addr,))

    report = {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "transport": "GMAIL_API_HTTPS_443",
        "tracked_prospects": len(tracked),
        "matched_replies_14d": len(found),
        "replies": found,
    }
    os.makedirs(os.path.dirname(REPLIES_REPORT), exist_ok=True)
    with open(REPLIES_REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)

    print(f"[OAUTH 443 REPLY WATCHER] Tracked={len(tracked)} | Matched Replies (14d)={len(found)}")
    for item in found[:10]:
        print(f"  - {item['from']} | {item['subject']} ({item['date']})")


if __name__ == "__main__":
    main()