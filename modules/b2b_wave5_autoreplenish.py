import concurrent.futures
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
MIN_QUEUE_THRESHOLD = 15

TARGETS = [
    ("Territory Studio", "https://territorystudio.com", "Sci-Fi UI & 3D Motion Studio"),
    ("Perception NYC", "https://experienceperception.com", "Futuristic VFX & Design Lab"),
    ("Scholar", "https://helloscholar.com", "Design & 3D Production Studio"),
    ("Nexus Studios", "https://nexusstudios.com", "Animation & Real-Time 3D Studio"),
    ("Blinkink", "https://blinkink.co.uk", "Mixed-Media Animation Studio"),
    ("Passion Pictures", "https://passion-pictures.com", "Global Animation & VFX Studio"),
    ("Roof Studio", "https://roofstudio.tv", "3D Character & Visual Studio"),
    ("Platige Image", "https://platige.com", "CGI, VFX & Cinematics Studio"),
    ("Unit Image", "https://unit-image.fr", "High-End 3D Cinematics Studio"),
    ("Mainframe North", "https://mainframenorth.com", "Motion & Visual Systems Studio"),
    ("Antibody", "https://antibody.tv", "Title Design & 3D Studio"),
    ("The Sequence Group", "https://thesequencegroup.com", "Game & Brand Motion Studio"),
    ("Artjail", "https://artjail.com", "Commercial VFX Studio"),
    ("Carbon VFX", "https://carbonvfx.com", "VFX, Design & CGI Studio"),
    ("Blackmath", "https://blackmath.com", "Creative Production & 3D Studio"),
    ("Dress Code", "https://dresscodeny.com", "Design & Commercial Film Studio"),
    ("Loyal Kaspar", "https://loyalkaspar.com", "Brand Motion & Identity Agency"),
    ("Trollback + Company", "https://trollback.com", "Design & Motion Systems"),
    ("Gretel NY", "https://gretelny.com", "Brand Strategy & Visual Systems"),
    ("Collins", "https://wearecollins.com", "Brand Experience & Design"),
    ("B-Reel", "https://b-reel.com", "Creative Tech & Production"),
    ("Red Antler", "https://redantler.com", "Brand Launch & Creative Agency"),
    ("Work & Co", "https://work.co", "Digital Product & Design Studio"),
    ("AKQA", "https://www.akqa.com", "Global Creative & Innovation Agency"),
    ("Mill+ Studio", "https://www.themill.com", "Global VFX & Direction Studio"),
]

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
BAD_SUBSTR = ("wixpress", "sentry", "example.com", "yourdomain", ".png", ".jpg", ".svg", ".webp", "noreply", "no-reply", "privacy@", "gdpr@", "dmca@", "abuse@", "careers@", "jobs@", "hr@")
PREF_PREFIX = ("hello@", "hi@", "newbiz@", "info@", "sales@", "contact@", "studio@", "business@", "team@", "projects@")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def has_mx(domain: str) -> bool:
    try:
        r = subprocess.run(["nslookup", "-type=mx", domain], capture_output=True, text=True, timeout=5)
        out = (r.stdout or "").lower()
        return "mail exchanger" in out or "mx preference" in out
    except Exception:
        return False


def scan_agency(item):
    name, base_url, niche = item
    domain = re.sub(r"^https?://(www\.)?", "", base_url).split("/")[0].lower()
    root_tok = domain.split(".")[0]
    found = set()
    for suffix in ("", "/contact", "/contact-us", "/about"):
        try:
            r = requests.get(base_url.rstrip("/") + suffix, headers=HEADERS, timeout=5)
            if r.status_code != 200:
                continue
            for m in EMAIL_RE.findall(r.text):
                em = m.lower().strip(".")
                if any(b in em for b in BAD_SUBSTR) or len(em) > 64:
                    continue
                if root_tok in em.split("@")[-1]:
                    found.add(em)
        except Exception:
            continue
        if found:
            break
    if not found:
        return None
    best = sorted(found, key=lambda e: (0 if any(e.startswith(p) for p in PREF_PREFIX) else 1, len(e)))[0]
    if not has_mx(best.split("@")[-1]):
        return None
    return {"company": name, "email": best, "site": base_url, "niche": niche}


def main():
    force = "--force" in sys.argv
    with sqlite3.connect(CRM_DB) as con:
        cur_q = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
        existing_emails = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        existing_cos = {r[0].lower() for r in con.execute("SELECT company FROM prospects WHERE company IS NOT NULL").fetchall()}
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]

    if cur_q >= MIN_QUEUE_THRESHOLD and not force:
        print(f"[WAVE 5 GUARD] Queue healthy: QUEUED_B2B={cur_q} (>= {MIN_QUEUE_THRESHOLD}). Skipping harvest.")
        return

    to_scan = [t for t in TARGETS if t[0].lower() not in existing_cos]
    print(f"[WAVE 5 AUTOREPLENISH] Scanning {len(to_scan)} Tier-1 VFX/Brand studios (8 threads)...")
    hits = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(scan_agency, to_scan):
            if res and res["email"].lower() not in existing_emails:
                hits.append(res)
                existing_emails.add(res["email"].lower())
                print(f"  [+MX OK] {res['company']:22s} | {res['email']} ({res['niche']})")

    now_iso = datetime.now(timezone.utc).isoformat()
    inserted = 0
    with sqlite3.connect(CRM_DB) as con:
        for h in hits:
            rec = {
                "company": h["company"],
                "contact": "Executive Producer",
                "email": h["email"],
                "stage": "QUEUED_B2B",
                "notes": f"{h['niche']} | Ideal fit: Turnkey 4D/5D VFX & Creator Stack ($1,500) | Site: {h['site']}",
                "followup_count": 0,
                "created_utc": now_iso,
                "updated_utc": now_iso,
                "website": h["site"],
                "source": "wave5_autoreplenish",
            }
            use_cols = [c for c in rec if c in cols]
            con.execute(f"INSERT INTO prospects ({','.join(use_cols)}) VALUES ({','.join(['?']*len(use_cols))})", [rec[c] for c in use_cols])
            inserted += 1
        total_q = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
        total_all = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]

    print(f"[WAVE 5 COMPLETE] +{inserted} new MX-verified studios -> QUEUED_B2B={total_q} (~{round(total_q/5, 1)} days runway) | Total CRM={total_all}")


if __name__ == "__main__":
    main()