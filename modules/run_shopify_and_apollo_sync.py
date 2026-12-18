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
CLONER_FP = os.path.join(ROOT, "modules", "clone_codex_to_connected_printify_shop.py")
IMPORT_FP = os.path.join(ROOT, "modules", "import_agency_leads.py")
NOW_ISO = datetime.now(timezone.utc).isoformat()

print("=" * 76)
print(" [1/4] PRINTIFY -> SHOPIFY / TIKTOK CODEX CLONE & PUBLISH CHECK")
print("=" * 76)
if os.path.exists(CLONER_FP):
    subprocess.run([sys.executable, CLONER_FP], cwd=ROOT, check=False)
else:
    print("  [WARN] modules/clone_codex_to_connected_printify_shop.py not found.")

print("\n" + "=" * 76)
print(" [2/4] CRM OPT-OUT/BOUNCE CLEANUP & AUTO-CLOSER COMPLIANCE GUARD")
print("=" * 76)
if os.path.exists(CRM_DB):
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        updates = [
            ("rajan@kometmedia.com", "DO_NOT_CONTACT"),
            ("office@focuspocusmedia.com", "BOUNCED"),
            ("hello@motionvillee.com", "CONTACTED"),
            ("toomer1980@gmail.com", "INTERNAL_TEST"),
            ("ttoomer1027@gmail.com", "INTERNAL_TEST"),
        ]
        for em, st in updates:
            if "updated_utc" in cols:
                n = con.execute("UPDATE prospects SET stage=?, updated_utc=? WHERE LOWER(email)=?", (st, NOW_ISO, em)).rowcount
            else:
                n = con.execute("UPDATE prospects SET stage=? WHERE LOWER(email)=?", (st, em)).rowcount
            print(f"  [CRM] {em:<30} -> {st:<15} (rows={n})")
        con.commit()

if os.path.exists(CLOSER_FP):
    src = open(CLOSER_FP, encoding="utf-8-sig").read()
    old_opt = 'if any(k in sl for k in ("unsubscribe", "remove me", "stop emailing", "not interested", "opt out")):'
    new_opt = 'if re.search(r"\\b(stop|unsubscribe|opt[- ]?out|remove me|do not contact|not interested|no thanks)\\b", sl):'
    if old_opt in src:
        src = src.replace(old_opt, new_opt, 1)
        print("  [PATCHED] Strict word-boundary stop/opt-out guard enabled.")
    old_ooo = 'if any(k in sl for k in ("out of office", "automatic reply", "auto-reply", "vacation")):'
    new_ooo = (
        'if any(k in sl for k in ("out of office", "automatic reply", "auto-reply", "vacation", '
        '"thank you for reaching out", "will review the email", "get back to you shortly", "delivery status notification")):'
    )
    if old_ooo in src:
        src = src.replace(old_ooo, new_ooo, 1)
        print("  [PATCHED] Intake auto-ack & bounce guard enabled.")
    src = src.replace("Thomas Toomer II", "Thomas Toomer")
    with open(CLOSER_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    py_compile.compile(CLOSER_FP, doraise=True)

if os.path.exists(DISP_FP):
    dsrc = open(DISP_FP, encoding="utf-8-sig").read()
    if "Thomas Toomer II" in dsrc:
        dsrc = dsrc.replace("Thomas Toomer II", "Thomas Toomer")
        with open(DISP_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(dsrc)
        py_compile.compile(DISP_FP, doraise=True)
        print("  [PATCHED] Updated dispatcher signature -> Thomas Toomer.")

print("\n" + "=" * 76)
print(" [3/4] APOLLO / CLUTCH CSV IMPORT & 15-EMAIL DRY-RUN PREVIEW")
print("=" * 76)
if os.path.exists(IMPORT_FP):
    subprocess.run([sys.executable, IMPORT_FP], cwd=ROOT, check=False)
else:
    print("  [WARN] modules/import_agency_leads.py not found.")

if os.path.exists(CRM_DB):
    with sqlite3.connect(CRM_DB) as con:
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
        active = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage) NOT IN ('DO_NOT_CONTACT','BOUNCED','INTERNAL_TEST')").fetchone()[0]
        queued = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
    print(f"\n  [CRM STATUS] Stages={stages}")
    print(f"  [CAPACITY]   ActiveExternal={active} | QUEUED_B2B={queued} | RemainingTo645Target={max(0, 645 - active)}")

print("\n" + "=" * 76)
print(" [4/4] SAFE AUTO-CLOSER, 10/10 PRE-FLIGHT & OFF-ONEDRIVE BACKUP")
print("=" * 76)
if os.path.exists(CLOSER_FP):
    subprocess.run([sys.executable, CLOSER_FP, "--live"], cwd=ROOT, check=False)
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "final_60day_preflight_signoff.py")], cwd=ROOT, check=False)
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "backup_off_onedrive.py")], cwd=ROOT, check=False)
