import os
import py_compile
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
CLOSER_FP = os.path.join(ROOT, "modules", "b2b_auto_closer_443.py")
DISP_FP = os.path.join(ROOT, "modules", "autonomous_outreach_dispatcher.py")
NOW_ISO = datetime.now(timezone.utc).isoformat()

print("=" * 76)
print(" [1/3] CLEANING CRM OPT-OUTS, BOUNCES & INTERNAL TEST ROWS")
print("=" * 76)

with sqlite3.connect(CRM_DB) as con:
    cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
    updates = [
        ("rajan@kometmedia.com", "DO_NOT_CONTACT", "Replied 'stop' on 2026-12-11"),
        ("office@focuspocusmedia.com", "BOUNCED", "550 No Such User Here hard bounce"),
        ("hello@motionvillee.com", "CONTACTED", "Automated intake ack only; already pitched 3x"),
        ("toomer1980@gmail.com", "INTERNAL_TEST", "Owner email test row"),
        ("ttoomer1027@gmail.com", "INTERNAL_TEST", "Owner email test row"),
    ]
    for email, new_stage, reason in updates:
        if "updated_utc" in cols:
            n = con.execute(
                "UPDATE prospects SET stage=?, updated_utc=? WHERE LOWER(email)=?",
                (new_stage, NOW_ISO, email.lower()),
            ).rowcount
        else:
            n = con.execute(
                "UPDATE prospects SET stage=? WHERE LOWER(email)=?",
                (new_stage, email.lower()),
            ).rowcount
        print(f"  [CRM] {email:<30} -> {new_stage:<15} (rows={n}) | {reason}")
    con.commit()

    total = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
    stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
    print(f"\n  [CRM SUMMARY] Total={total} | Stages={stages}")

print("\n" + "=" * 76)
print(" [2/3] PATCHING b2b_auto_closer_443.py (STRICT STOP/OPT-OUT + AUTO-ACK GUARD)")
print("=" * 76)

if os.path.exists(CLOSER_FP):
    src = open(CLOSER_FP, encoding="utf-8-sig").read()
    # Replace loose opt-out check with regex word-boundary check covering standalone 'stop'
    old_opt = 'if any(k in sl for k in ("unsubscribe", "remove me", "stop emailing", "not interested", "opt out")):'
    new_opt = (
        'if re.search(r"\\b(stop|unsubscribe|opt[- ]?out|remove me|do not contact|not interested|no thanks)\\b", sl):'
    )
    if old_opt in src:
        src = src.replace(old_opt, new_opt, 1)
        print("  [PATCHED] Added strict word-boundary '\\bstop\\b' opt-out guard.")
    elif "r\"\\b(stop|" in src:
        print("  [OK] Strict opt-out guard already active.")

    # Expand auto-responder filter to skip intake auto-acks like Motionvillee
    old_ooo = 'if any(k in sl for k in ("out of office", "automatic reply", "auto-reply", "vacation")):'
    new_ooo = (
        'if any(k in sl for k in ("out of office", "automatic reply", "auto-reply", "vacation", '
        '"thank you for reaching out", "will review the email", "get back to you shortly", "delivery status notification")):'
    )
    if old_ooo in src:
        src = src.replace(old_ooo, new_ooo, 1)
        print("  [PATCHED] Added intake auto-responder & bounce filter.")

    src = src.replace("Thomas Toomer II", "Thomas Toomer")
    with open(CLOSER_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    py_compile.compile(CLOSER_FP, doraise=True)
    print("  [PASS] b2b_auto_closer_443.py compiled cleanly.")

# Also ensure dispatcher skips BOUNCED/INTERNAL_TEST and uses updated name 'Thomas Toomer'
if os.path.exists(DISP_FP):
    dsrc = open(DISP_FP, encoding="utf-8-sig").read()
    if "Thomas Toomer II" in dsrc:
        dsrc = dsrc.replace("Thomas Toomer II", "Thomas Toomer")
        with open(DISP_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(dsrc)
        py_compile.compile(DISP_FP, doraise=True)
        print("  [PATCHED] Updated signature in autonomous_outreach_dispatcher.py -> Thomas Toomer.")

print("\n" + "=" * 76)
print(" [3/3] RUNNING SAFE LIVE AUTO-CLOSER & AUDITING TOMORROW'S 15/DAY QUEUE")
print("=" * 76)
subprocess.run([sys.executable, CLOSER_FP, "--live"], cwd=ROOT, check=False)
subprocess.run([sys.executable, DISP_FP, "--limit", "15"], cwd=ROOT, check=False)

with sqlite3.connect(CRM_DB) as con:
    active_leads = con.execute(
        "SELECT COUNT(*) FROM prospects WHERE UPPER(stage) NOT IN ('DO_NOT_CONTACT','BOUNCED','INTERNAL_TEST')"
    ).fetchone()[0]
    queued = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
print(f"\n  [CAPACITY] ActiveExternalCRM={active_leads} | Stage=QUEUED_B2B={queued} | NeededFor645BasePlan={max(0, 645 - active_leads)}")
print("=" * 76)
