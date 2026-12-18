import csv
import glob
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
BASE_TARGET = 645

os.makedirs(LEAD_INBOX, exist_ok=True)
os.makedirs(PITCH_DIR, exist_ok=True)


def write_pitch_file(company, email, idx):
    slug = re.sub(r"[^a-z0-9]+", "_", company.lower()).strip("_")[:28] or f"agency_{idx}"
    fp = os.path.join(PITCH_DIR, f"T1_IMPORT_{idx:04d}_{slug}.txt")
    if os.path.exists(fp):
        return False
    body = (
        f"To: {email}\n"
        f"Subject: Live 4K 4D VFX & AI Pipeline Blueprint for {company}\n\n"
        f"Hi {company} team,\n\n"
        "We render native 3840x2160 4K volumetric 4D geometric VFX loops and 432Hz harmonic soundscapes "
        "built for agency explainers, reels, and client title sequences.\n\n"
        "- Live 4K Sample: https://youtu.be/GB62pokYJSs\n"
        "- Studio 4D VFX Pack ($499, instant commercial rights): https://sovereigncore-gateway.onrender.com/catalog?sku=animation_studio_4d_pack&src=b2b_import\n"
        "- Turnkey Creator Stack ($1,500): https://sovereigncore-gateway.onrender.com/catalog?sku=fullstorefront&src=b2b_import\n\n"
        "Reply with 2 brand hex colors and I will send back a custom 15-second 4K test bumper within 24 hours.\n\n"
        "Best,\n"
        "Thomas Toomer\n"
        "Oracle Systems LLC\n"
    )
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    return True


def find_lead_csvs():
    search_dirs = [
        LEAD_INBOX,
        os.path.join(os.path.expanduser("~"), "Downloads"),
        os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"),
        os.path.join(os.path.expanduser("~"), "Desktop"),
    ]
    valid = []
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for fp in glob.glob(os.path.join(d, "*.csv")):
            bn = os.path.basename(fp).lower()
            if any(skip in bn for skip in ("tiktok", "printify", "stripe", "codex")):
                continue
            try:
                with open(fp, encoding="utf-8-sig", errors="replace", newline="") as f:
                    hdr = next(csv.reader(f), [])
                low_hdr = [str(h or "").strip().lower() for h in hdr]
                if any("email" in h for h in low_hdr):
                    valid.append(fp)
            except Exception:
                pass
    return sorted(set(valid))


def main():
    print("=" * 76)
    print(" [2/3] APOLLO/CLUTCH AGENCY CSV IMPORT & 15/DAY B2B SPRINT VERIFICATION")
    print("=" * 76)

    csv_files = find_lead_csvs()
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        # Promote any prior stage='NEW' imports to QUEUED_B2B so dispatcher picks them up
        promoted = con.execute("UPDATE prospects SET stage='QUEUED_B2B' WHERE UPPER(stage)='NEW'").rowcount
        before = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}

        added, skipped_dupes, pitches = 0, 0, 0
        now_iso = datetime.now(timezone.utc).isoformat()

        for fp in csv_files:
            file_added = 0
            try:
                with open(fp, encoding="utf-8-sig", errors="replace", newline="") as f:
                    for row in csv.DictReader(f):
                        low = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
                        email = ""
                        for ek in ("email", "work email", "contact email", "person email", "email address"):
                            if low.get(ek):
                                email = low[ek]
                                break
                        if not email:
                            for k, v in low.items():
                                if "email" in k and EMAIL_RE.match(v):
                                    email = v
                                    break
                        if not EMAIL_RE.match(email):
                            continue
                        if email.lower() in existing:
                            skipped_dupes += 1
                            continue
                        company = (
                            low.get("company")
                            or low.get("company name")
                            or low.get("organization")
                            or low.get("account name")
                            or email.split("@")[1].split(".")[0].title()
                        )
                        if "updated_utc" in cols:
                            con.execute(
                                "INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)",
                                (company, email, now_iso),
                            )
                        else:
                            con.execute(
                                "INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')",
                                (company, email),
                            )
                        existing.add(email.lower())
                        added += 1
                        file_added += 1
                        if write_pitch_file(company, email, len(existing)):
                            pitches += 1
                print(f"  [SCANNED CSV] {os.path.basename(fp)} -> +{file_added} new lead(s)")
            except Exception as ex:
                print(f"  [WARN CSV]    {os.path.basename(fp)}: {str(ex)[:110]}")
        con.commit()

        after = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    gap = max(0, BASE_TARGET - after)
    print(f"  [CRM TOTALS]  Before={before} | Imported={added} | DupesSkipped={skipped_dupes} | PromotedToQueued={promoted} | After={after}")
    print(f"  [CRM STAGES]  {stages} | NewPitchFiles={pitches} | RemainingTo645Target={gap}")
    if not csv_files:
        print(f"  [NO CSV YET]  Export from Apollo/Clutch into Downloads or: {LEAD_INBOX}")
        print("                Then re-run: python modules\\import_agency_leads.py")

    print("\n--- DRY-RUN CHECK: NEXT 15-EMAIL SPRINT (ZERO EMAILS SENT) ---")
    subprocess.run([sys.executable, os.path.join(ROOT, "modules", "autonomous_outreach_dispatcher.py"), "--limit", "15"], cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
