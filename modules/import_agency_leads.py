import csv
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
LEAD_INBOX = os.path.join(ROOT, "data", "lead_imports")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
TARGET_NET_NEW = 613

os.makedirs(LEAD_INBOX, exist_ok=True)
os.makedirs(PITCH_DIR, exist_ok=True)


def write_pitch_file(company, email, idx):
    slug = re.sub(r"[^a-z0-9]+", "_", company.lower()).strip("_")[:28] or f"agency_{idx}"
    fp = os.path.join(PITCH_DIR, f"T1_IMPORT_{idx:04d}_{slug}.txt")
    if os.path.exists(fp):
        return False
    body = (
        f"To: {email}\n"
        f"Subject: Turnkey Studio-Grade 4K 4D Geometric VFX & Reels Pack for {company}\n\n"
        f"Hi {company} team,\n\n"
        "We render native 3840x2160 4K volumetric 4D geometric VFX loops and 432Hz harmonic soundscapes "
        "built for agency explainers, reels, and client title sequences.\n\n"
        "- Live 4K Sample: https://youtu.be/oyG6y1fFBy0\n"
        "- Studio 4D VFX Pack ($499, instant commercial rights): https://sovereigncore-gateway.onrender.com/catalog?sku=animation_studio_4d_pack&src=b2b_import\n"
        "- Turnkey Creator Stack ($1,500): https://sovereigncore-gateway.onrender.com/catalog?sku=fullstorefront&src=b2b_import\n\n"
        "Reply with 2 brand hex colors and I will send back a custom 15-second 4K test bumper within 24 hours.\n\n"
        "Best,\n"
        "Thomas Toomer\n"
        "Oracle Systems\n"
    )
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    return True


def import_csv_files(con, cols):
    # Scan data/lead_imports/*.csv and Downloads/*agency*.csv or *leads*.csv
    candidates = (
        glob.glob(os.path.join(LEAD_INBOX, "*.csv"))
        + glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "*lead*.csv"))
        + glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "*agenc*.csv"))
        + glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "*apollo*.csv"))
    )
    existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
    added, pitches = 0, 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for fp in sorted(set(candidates)):
        try:
            with open(fp, encoding="utf-8-sig", errors="replace", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    low = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
                    email = low.get("email") or low.get("work email") or low.get("contact email") or ""
                    if not EMAIL_RE.match(email) or email.lower() in existing:
                        continue
                    company = low.get("company") or low.get("company name") or low.get("organization") or email.split("@")[1].split(".")[0].title()
                    stage = "NEW"
                    if "updated_utc" in cols:
                        con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, ?, ?)", (company, email, stage, now_iso))
                    else:
                        con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, ?)", (company, email, stage))
                    existing.add(email.lower())
                    added += 1
                    if write_pitch_file(company, email, len(existing)):
                        pitches += 1
        except Exception as ex:
            print(f"  [WARN CSV] {os.path.basename(fp)}: {str(ex)[:100]}")
    con.commit()
    return added, pitches, len(candidates)


def main():
    print("=" * 74)
    print(" B2B LEAD PIPELINE AUDIT & BULK AGENCY IMPORTER (TARGET: +613 LEADS)")
    print("=" * 74)

    # 1. Run existing weekly auto-replenisher if present
    for mod in ("b2b_auto_replenish.py", "b2b_lead_replenisher.py", "autonomous_b2b_replenisher.py"):
        mp = os.path.join(ROOT, "modules", mod)
        if os.path.exists(mp):
            print(f"  [RUNNING] modules/{mod} ...")
            subprocess.run([sys.executable, mp], cwd=ROOT, check=False)
            break

    # 2. Audit pronode_crm.db & import any CSV exports found
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        before = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        added, pitches, csv_cnt = import_csv_files(con, cols)
        after = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    gap = max(0, (32 + TARGET_NET_NEW) - after)
    print(f"  [CRM COUNT]  Before={before} | ImportedFromCSV={added} ({csv_cnt} file(s) scanned) | After={after}")
    print(f"  [CRM STAGES] {stages} | NewPitchFiles={pitches}")
    print(f"  [DROP ZONE]  Drop any Apollo/Clutch/Google Maps CSV into: {LEAD_INBOX}")
    print(f"  [NEXT STEP]  Re-run 'python modules\\import_agency_leads.py' -> Remaining to 645 Base Plan target: {gap}")
    print("=" * 74)


if __name__ == "__main__":
    main()
