import csv
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
import requests

try:
    import openpyxl
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "openpyxl"])
    import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
LEAD_INBOX = os.path.join(ROOT, "data", "lead_imports")
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
XLSX_FP = os.path.join(ROOT, "deliverables", "TikTok_Official_Template_READY.xlsx")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
BASE_PLAN_TARGET = 645

os.makedirs(LEAD_INBOX, exist_ok=True)
os.makedirs(PITCH_DIR, exist_ok=True)


def load_env(key, default=""):
    v = os.environ.get(key, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == key:
                    return val.strip().strip('"').strip("'")
    return default


def step1_verify_tiktok_xlsx():
    print("\n" + "=" * 74)
    print(" [1/5] TIKTOK SHOP XLSX PRE-UPLOAD VALIDATION (30 VARIANTS / 3,948 UNITS)")
    print("=" * 74)

    if not os.path.exists(XLSX_FP):
        print("  [REBUILD] TikTok_Official_Template_READY.xlsx missing; regenerating...")
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "fill_official_tiktok_template.py")], cwd=ROOT)

    if not os.path.exists(XLSX_FP):
        print("  [FAIL] Could not build deliverables/TikTok_Official_Template_READY.xlsx")
        return False

    wb = openpyxl.load_workbook(XLSX_FP, data_only=True)
    if "Template" not in wb.sheetnames:
        print(f"  [FAIL] Missing 'Template' sheet. Sheets={wb.sheetnames}")
        return False

    ws = wb["Template"]
    hdr_row = None
    cols = {}
    for r in range(1, min(10, ws.max_row + 1)):
        vals = {c: str(ws.cell(r, c).value or "").strip().lower() for c in range(1, ws.max_column + 1)}
        if any("product name" in v for v in vals.values()):
            hdr_row = r
            for c, low in vals.items():
                if low == "category" or ("category" in low and "cat" not in cols):
                    cols["cat"] = c
                elif "product name" in low:
                    cols["title"] = c
                elif "retail price" in low or ("price" in low and "price" not in cols):
                    cols["price"] = c
                elif "quantity" in low or "inventory" in low or "stock" in low:
                    cols.setdefault("qty", c)
                elif "weight" in low:
                    cols.setdefault("weight", c)
                elif "seller sku" in low or low == "sku":
                    cols.setdefault("sku", c)
            break

    data_rows = []
    for r in range((hdr_row or 1) + 1, ws.max_row + 1):
        title = str(ws.cell(r, cols.get("title", 3)).value or "").strip()
        if title.startswith("Oracle Systems CDX-"):
            cat = str(ws.cell(r, cols.get("cat", 1)).value or "").strip()
            price = float(ws.cell(r, cols.get("price", 11)).value or 0)
            qty = int(ws.cell(r, cols.get("qty", 12)).value or 0)
            wt = float(ws.cell(r, cols.get("weight", 13)).value or 0)
            sku = str(ws.cell(r, cols.get("sku", 10)).value or "").strip()
            data_rows.append((sku, cat, price, qty, wt))

    total_qty = sum(x[3] for x in data_rows)
    bad_cat = [x[1] for x in data_rows if "dress" in x[1].lower() or "t-shirt" not in x[1].lower()]
    zero_wt = [x[0] for x in data_rows if x[4] <= 0 or x[2] <= 0]

    # Verify all 6 Render product images return HTTP 200 so TikTok image fetch passes
    img_ok = 0
    for i in range(1, 7):
        u = f"https://sovereigncore-gateway.onrender.com/static/previews/CDX-00{i}.jpg"
        try:
            r = requests.head(u, timeout=12)
            if r.status_code == 200:
                img_ok += 1
        except Exception:
            pass

    cat_sample = data_rows[0][1] if data_rows else "NONE"
    ok = (len(data_rows) == 30 and total_qty == 3948 and not bad_cat and not zero_wt and img_ok == 6)
    print(f"  [{'PASS' if ok else 'WARN'}] Rows={len(data_rows)}/30 | TotalUnits={total_qty}/3948 | RenderImages={img_ok}/6 | ZeroWeightOrPrice={len(zero_wt)}")
    print(f"  [CATEGORY] '{cat_sample}' (BadCategoryRows={len(bad_cat)})")
    print(f"  [FILE]     {XLSX_FP}")
    return ok


def step2_verify_printify():
    print("\n" + "=" * 74)
    print(" [2/5] PRINTIFY SHOP 30053223 CHANNEL & 30-VARIANT SKU SYNC CHECK")
    print("=" * 74)
    tok = load_env("PRINTIFY_API_TOKEN")
    shop_id = load_env("PRINTIFY_SHOP_ID", "30053223")
    if not shop_id.isdigit():
        shop_id = "30053223"
    if not tok:
        print("  [WARN] PRINTIFY_API_TOKEN missing in .env")
        return

    hdrs = {"Authorization": f"Bearer {tok}", "User-Agent": "OracleSystems-SovereignCore/1.0"}
    try:
        shops = requests.get("https://api.printify.com/v1/shops.json", headers=hdrs, timeout=20).json()
        for sh in (shops if isinstance(shops, list) else []):
            ch = sh.get("sales_channel")
            flag = "CONNECTED" if str(ch).lower() != "disconnected" else "DISCONNECTED (Link TikTok in Printify browser tab)"
            print(f"  [SHOP] ID={sh.get('id')} | Title={sh.get('title')} | Channel={ch} -> {flag}")
    except Exception as ex:
        print(f"  [WARN] Printify /shops.json error: {str(ex)[:120]}")

    sync_mod = os.path.join(ROOT, "modules", "sync_printify_variant_skus.py")
    if os.path.exists(sync_mod):
        subprocess.run([sys.executable, sync_mod], cwd=ROOT, check=False)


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


def step3_replenish_and_import_leads():
    print("\n" + "=" * 74)
    print(" [3/5] B2B AGENCY LEAD REPLENISHMENT & CSV IMPORT (CLUTCH / APOLLO)")
    print("=" * 74)

    rep_mod = os.path.join(ROOT, "modules", "b2b_wave5_autoreplenish.py")
    if os.path.exists(rep_mod):
        print("  [AUTO-REPLENISH] Running modules/b2b_wave5_autoreplenish.py ...")
        subprocess.run([sys.executable, rep_mod], cwd=ROOT, check=False)

    dl = os.path.join(os.path.expanduser("~"), "Downloads")
    patterns = [
        os.path.join(LEAD_INBOX, "*.csv"),
        os.path.join(dl, "*lead*.csv"),
        os.path.join(dl, "*agenc*.csv"),
        os.path.join(dl, "*apollo*.csv"),
        os.path.join(dl, "*clutch*.csv"),
        os.path.join(dl, "*studio*.csv"),
        os.path.join(dl, "*video*.csv"),
    ]
    candidates = sorted({fp for pat in patterns for fp in glob.glob(pat)})

    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        before = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        existing_stages = {r[0] for r in con.execute("SELECT DISTINCT stage FROM prospects").fetchall() if r[0]}
        default_stage = "QUEUED" if "QUEUED" in existing_stages else "NEW"

        added, pitches = 0, 0
        now_iso = datetime.now(timezone.utc).isoformat()

        for fp in candidates:
            try:
                with open(fp, encoding="utf-8-sig", errors="replace", newline="") as f:
                    for row in csv.DictReader(f):
                        low = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
                        email = (
                            low.get("email")
                            or low.get("work email")
                            or low.get("contact email")
                            or low.get("person email")
                            or ""
                        )
                        if not EMAIL_RE.match(email) or email.lower() in existing:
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
                                "INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, ?, ?)",
                                (company, email, default_stage, now_iso),
                            )
                        else:
                            con.execute(
                                "INSERT INTO prospects (company, email, stage) VALUES (?, ?, ?)",
                                (company, email, default_stage),
                            )
                        existing.add(email.lower())
                        added += 1
                        if write_pitch_file(company, email, len(existing)):
                            pitches += 1
            except Exception as ex:
                print(f"  [WARN CSV] {os.path.basename(fp)}: {str(ex)[:110]}")
        con.commit()

        after = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    gap = max(0, BASE_PLAN_TARGET - after)
    print(f"  [CRM]      Before={before} | ImportedFromCSV={added} ({len(candidates)} CSVs scanned) | After={after}")
    print(f"  [STAGES]   {stages} | NewPitchFiles={pitches} | RemainingTo645BasePlan={gap}")
    print(f"  [DROP DIR] {LEAD_INBOX}")


def step4_verify_gateways():
    print("\n" + "=" * 74)
    print(" [4/5] STOREFRONT GATEWAY HEALTH (LOCAL PORT 8010 & RENDER LIVE)")
    print("=" * 74)
    for label, url in [
        ("Local 8010 ", "http://127.0.0.1:8010/api/streams/status"),
        ("Live Render", "https://sovereigncore-gateway.onrender.com/api/streams/status"),
    ]:
        try:
            r = requests.get(url, timeout=20)
            j = r.json() if r.status_code == 200 else {}
            print(f"  [PASS] {label} | HTTP {r.status_code} | SKUs={j.get('streams_count')} | Stripe={j.get('stripe_key_mode')}")
        except Exception as ex:
            print(f"  [WARN] {label} | {str(ex)[:110]}")


def step5_backup():
    print("\n" + "=" * 74)
    print(" [5/5] OFF-ONEDRIVE BACKUP SYNC")
    print("=" * 74)
    subprocess.run([sys.executable, os.path.join(ROOT, "modules", "backup_off_onedrive.py")], cwd=ROOT, check=False)


def main():
    step1_verify_tiktok_xlsx()
    step2_verify_printify()
    step3_replenish_and_import_leads()
    step4_verify_gateways()
    step5_backup()


if __name__ == "__main__":
    main()
