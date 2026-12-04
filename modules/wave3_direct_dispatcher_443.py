import base64
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=b2b_wave"


def main():
    live = "--send" in sys.argv
    limit = 5
    if "--limit" in sys.argv:
        try:
            limit = int(sys.argv[sys.argv.index("--limit") + 1])
        except Exception:
            pass

    with sqlite3.connect(CRM_DB) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT id, company, email, notes FROM prospects "
            "WHERE UPPER(stage) = 'QUEUED_B2B' AND email LIKE '%@%' "
            "ORDER BY id ASC LIMIT ?",
            (limit,),
        ).fetchall()

    print(f"[WAVE 3 DIRECT 443] Mode={'LIVE' if live else 'DRY-RUN'} | Queued Batch: {len(rows)}")
    if not rows or not live:
        for r in rows:
            print(f"  -> #{r['id']} {r['company']} <{r['email']}>")
        return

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

    sent = 0
    for r in rows:
        niche = (r["notes"] or "Motion & Visual Production").split("|")[0].strip()
        subj = f"Turnkey 4K 4D/5D Geometric VFX & Polytope Pipeline for {r['company']}"
        body = (
            f"Hi {r['company']} team,\n\n"
            f"Big fan of your work in {niche}. I run Oracle Systems LLC, where we built an automated 4D/5D polytope, "
            "Mobius geometry, and 432Hz/528Hz harmonic rendering pipeline designed to slot directly into studio client reels and high-impact visual campaigns.\n\n"
            "You can preview our live 24/7 production tiers (from $49 custom aura/VFX packs up to our $1,500 Turnkey 4D/5D Creator Stack) right here:\n"
            f"{CATALOG_URL}\n\n"
            "If you have an upcoming campaign that could use a signature mathematical/4D visual hook, reply 'sample' and I will render a custom 15-second 4K clip for your team within 24 hours.\n\n"
            "Best,\nThomas Toomer\nFounder, Oracle Systems LLC\nToomer1980@gmail.com"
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
                    "UPDATE prospects SET stage='CONTACTED', last_contacted_utc=?, updated_utc=? WHERE id=?",
                    (now_iso, now_iso, r["id"]),
                )
            sent += 1
            print(f"  [SENT LIVE] {r['company']:18s} <{r['email']}> -> id={resp.json().get('id')}")
        else:
            print(f"  [FAIL] {r['email']} -> HTTP {resp.status_code}: {resp.text[:140]}")
    print(f"[WAVE 3 DIRECT 443] Dispatched: {sent}/{len(rows)}")


if __name__ == "__main__":
    main()