import base64
import json
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=b2b_followup"


def main():
    live = "--send" in sys.argv
    cap = 10
    if not os.path.exists(CRM_DB):
        print("[INFO] CRM DB missing.")
        return

    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=3)).isoformat()

    with sqlite3.connect(CRM_DB) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT id, company, email, stage, COALESCE(followup_count, 0) AS fcnt, last_contacted_utc "
            "FROM prospects WHERE UPPER(stage) = 'CONTACTED' AND email LIKE '%@%' "
            "AND COALESCE(followup_count, 0) < 3 "
            "AND (last_contacted_utc IS NULL OR last_contacted_utc <= ?) "
            "ORDER BY last_contacted_utc ASC LIMIT ?",
            (cutoff, cap),
        ).fetchall()

    print(f"[FOLLOWUP 443] Mode={'LIVE' if live else 'DRY-RUN'} | Eligible (>=3d cooldown, <3 touches): {len(rows)}")
    if not rows or not live:
        for r in rows[:5]:
            print(f"  -> DUE: #{r['id']} {r['company']} <{r['email']}> (touches={r['fcnt']}, last={str(r['last_contacted_utc'])[:10]})")
        return

    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())

    sent = 0
    for r in rows:
        subj = f"Quick follow-up // 4D/5D Visual Stack & Live Portal for {r['company']}"
        body = (
            f"Hi {r['company']} team,\n\n"
            "Quick follow-up on my note earlier this week. Our 24/7 live production catalog and instant Stripe portal are now online if you'd like to review our 4K 4D/5D geometric VFX packs and turnkey creator stacks:\n\n"
            f"{CATALOG_URL}\n\n"
            "Happy to send a custom 15-second 4D render tailored to one of your current client campaigns—just reply 'sample' and I'll turn one around within 24 hours.\n\n"
            "Best,\nThomas Toomer\nOracle Systems LLC\nToomer1980@gmail.com"
        )
        msg = MIMEText(body, "plain", "utf-8")
        msg["To"] = r["email"]
        msg["Subject"] = subj
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
        resp = requests.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"},
            json={"raw": raw},
            timeout=20,
        )
        if resp.status_code == 200:
            now_iso = datetime.now(timezone.utc).isoformat()
            with sqlite3.connect(CRM_DB) as con:
                con.execute(
                    "UPDATE prospects SET followup_count = COALESCE(followup_count,0)+1, last_contacted_utc = ?, updated_utc = ? WHERE id = ?",
                    (now_iso, now_iso, r["id"]),
                )
            sent += 1
            print(f"  [SENT] {r['email']} -> id={resp.json().get('id')}")
        else:
            print(f"  [FAIL] {r['email']} -> HTTP {resp.status_code}: {resp.text[:140]}")
    print(f"[FOLLOWUP 443] Completed live follow-ups: {sent}/{len(rows)}")


if __name__ == "__main__":
    main()