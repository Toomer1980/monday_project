import csv
import glob
import io
import os
import re
import sqlite3
import subprocess
import sys
import zipfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
LEAD_INBOX = os.path.join(ROOT, "data", "lead_imports")
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
SKIP_FILES = ("tiktok", "printify", "stripe", "codex", "template", "ready")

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
        "- Instant $49 Starter Pack: https://sovereigncore-gateway.onrender.com/catalog?cat=core&src=b2b_import\n"
        "- Studio 4D VFX Pack ($499, commercial rights): https://sovereigncore-gateway.onrender.com/catalog?sku=animation_studio_4d_pack&src=b2b_import\n\n"
        "Reply with 2 brand hex colors and I will send back a custom 15-second 4K test bumper within 24 hours.\n\n"
        "Best,\n"
        "Thomas Toomer\n"
        "Oracle Systems LLC\n"
    )
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    return True


def iter_rows_from_file(fp):
    ext = os.path.splitext(fp)[1].lower()
    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else ","
        with open(fp, encoding="utf-8-sig", errors="replace", newline="") as f:
            for row in csv.DictReader(f, delimiter=delim):
                yield row
    elif ext == ".xlsx":
        try:
            import openpyxl
        except ImportError:
            return
        wb = openpyxl.load_workbook(fp, read_only=True, data_only=True)
        ws = wb.active
        it = ws.iter_rows(values_only=True)
        hdr = [str(h or "").strip() for h in next(it, ())]
        if any("email" in h.lower() for h in hdr):
            for vals in it:
                yield dict(zip(hdr, vals))
        wb.close()
    elif ext == ".zip":
        with zipfile.ZipFile(fp, "r") as zf:
            for name in zf.namelist():
                if name.lower().endswith(".csv"):
                    raw = zf.read(name).decode("utf-8-sig", errors="replace")
                    for row in csv.DictReader(io.StringIO(raw)):
                        yield row


def find_candidate_exports():
    home = os.path.expanduser("~")
    dirs = [
        LEAD_INBOX,
        os.path.join(home, "Downloads"),
        os.path.join(home, "Desktop"),
        os.path.join(home, "OneDrive", "Desktop"),
        os.path.join(home, "Documents"),
        os.path.join(home, "OneDrive", "Documents"),
    ]
    found = []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for pat in ("*.csv", "*.tsv", "*.xlsx", "*.zip"):
            for fp in glob.glob(os.path.join(d, pat)):
                bn = os.path.basename(fp).lower()
                if bn.startswith("~$") or any(s in bn for s in SKIP_FILES):
                    continue
                if pat == "*.zip" and not any(k in bn for k in ("apollo", "clutch", "lead", "agenc", "contact", "export")):
                    continue
                found.append(fp)
    return sorted(set(found))


def main():
    print("=" * 78)
    print(" [1/3] RUNNING WAVE 5 AUTO-REPLENISHER & DEEP EXPORT SCAN (CSV/XLSX/TSV/ZIP)")
    print("=" * 78)

    rep_fp = os.path.join(ROOT, "modules", "b2b_wave5_autoreplenish.py")
    if os.path.exists(rep_fp):
        print("  [RUNNING] modules/b2b_wave5_autoreplenish.py ...")
        subprocess.run([sys.executable, rep_fp], cwd=ROOT, check=False)

    candidates = find_candidate_exports()
    added_total = 0
    pitches_total = 0

    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        before = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        now_iso = datetime.now(timezone.utc).isoformat()

        for fp in candidates:
            file_added = 0
            try:
                for row in iter_rows_from_file(fp):
                    low = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
                    email = ""
                    for ek in ("email", "work email", "contact email", "person email", "email address"):
                        if low.get(ek) and EMAIL_RE.match(low[ek]):
                            email = low[ek]
                            break
                    if not email:
                        for k, v in low.items():
                            if "email" in k and EMAIL_RE.match(v):
                                email = v
                                break
                    if not email or email.lower() in existing:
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
                    added_total += 1
                    file_added += 1
                    if write_pitch_file(company, email, len(existing)):
                        pitches_total += 1
                if file_added > 0:
                    print(f"  [IMPORTED] {os.path.basename(fp)} -> +{file_added} new lead(s)")
            except Exception:
                pass
        con.commit()

        after = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

        # Diagnose why existing QUEUED_B2B rows yielded Batch Size: 0
        print("\n  [QUEUE DIAGNOSTIC] Inspecting existing QUEUED_B2B rows:")
        has_lc = "last_contacted_utc" in cols
        qsql = "SELECT company, email, last_contacted_utc FROM prospects WHERE UPPER(stage)='QUEUED_B2B' LIMIT 8" if has_lc else "SELECT company, email, '' FROM prospects WHERE UPPER(stage)='QUEUED_B2B' LIMIT 8"
        qrows = con.execute(qsql).fetchall()
        for co, em, lc in qrows:
            print(f"    - {str(co)[:24]:<24} | {str(em):<32} | last_contacted={lc or 'NEVER'}")

    print("-" * 78)
    print(f"  [CRM] Before={before} | DeepImported={added_total} (scanned {len(candidates)} file(s)) | After={after} | NewPitches={pitches_total}")
    print(f"  [STAGES] {stages} | RemainingTo645Target={max(0, 645 - after)}")
    print("=" * 78)


if __name__ == "__main__":
    main()
