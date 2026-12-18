import datetime as dt
import os
import sqlite3
import sys
import time


def main():
    pdir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    spacing_sec = int(sys.argv[3]) if len(sys.argv) > 3 else 35
    send_live = (len(sys.argv) > 4 and sys.argv[4].upper() == "LIVE")

    sys.path.insert(0, os.path.join(pdir, "Modules"))
    from google_mail_engine import send_oracle_email, load_env

    db_path = os.path.join(pdir, "data", "pronode_crm.db")
    if not os.path.exists(db_path):
        print("[INFO] pronode_crm.db not found.")
        return

    pub_url = load_env(pdir).get("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    rows = cur.execute(
        "SELECT id, company, contact, email, stage, notes FROM prospects "
        "WHERE lower(stage) IN ('lead', 'new') ORDER BY id ASC LIMIT ?",
        (limit,),
    ).fetchall()

    print(f"=== PRO_NODE ($49,999) OUTREACH SPRINT ({'LIVE HTTPS GMAIL API' if send_live else 'DRY-RUN'}) ===")
    print(f"Queued Leads: {len(rows)} (Cap: {limit} | Spacing: {spacing_sec}s)")
    if not rows:
        print("[INFO] 0 uncontacted Lead rows in pronode_crm.db.")
        conn.close()
        return

    today = dt.date.today()
    followup_date = (today + dt.timedelta(days=3)).isoformat()
    sent_cnt = 0

    for idx, r in enumerate(rows, 1):
        first = (r["contact"] or "Team").split()[0]
        subj = f"Dedicated Sovereign AI Node for {r['company']} (3-Min Live Sandbox)"
        body = (
            f"Hi {first},\n\n"
            f"We built Oracle Systems Pro_Node so teams like {r['company']} run autonomous 4D media pipelines, "
            f"CRM automation, and local AI inference on dedicated hardware with zero per-seat SaaS lock-in.\n\n"
            f"- Turnkey Deployment: $49,999 ($24,999.50 Milestone 1 ACH deposit, Stripe-verified)\n"
            f"- Live 4D Storefront Preview: {pub_url}/store\n\n"
            f"Open to a quick 3-minute live sandbox walkthrough this week?\n\n"
            f"Best regards,\nThomas Toomer\nOracle Systems LLC\n"
        )
        if send_live:
            via = send_oracle_email(pdir, r["email"], subj, body)
            now_z = dt.datetime.utcnow().isoformat() + "Z"
            new_notes = ((r["notes"] or "") + f" | Sprint emailed {today.isoformat()}").strip(" |")
            cur.execute(
                "UPDATE prospects SET stage='Contacted', next_followup=?, notes=?, updated_utc=? WHERE id=?",
                (followup_date, new_notes, now_z, r["id"]),
            )
            conn.commit()
            sent_cnt += 1
            print(f"  [SENT {idx}/{len(rows)}] #{r['id']} {r['company']} <{r['email']}> via {via} -> Follow-up: {followup_date}")
            if idx < len(rows) and spacing_sec > 0:
                time.sleep(spacing_sec)
        else:
            print(f"  [PREVIEW {idx}/{len(rows)}] #{r['id']} {r['company']} <{r['email']}> | {subj}")

    conn.close()
    print(f"[DONE] Sent: {sent_cnt}/{len(rows)}")


if __name__ == "__main__":
    main()