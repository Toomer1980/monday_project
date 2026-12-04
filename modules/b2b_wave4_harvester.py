import concurrent.futures
import os
import re
import sqlite3
import subprocess
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")

TARGETS = [
    ("Found Studio", "https://found-studio.com", "3D Visual & CGI Studio"),
    ("Niceshit Studio", "https://niceshit.studio", "Animation & Motion Direction"),
    ("Loomo Studio", "https://loomo.tv", "Motion & Visual Design"),
    ("Playful Studio", "https://playful.studio", "Creative Motion Studio"),
    ("Ravie Co", "https://ravie.co", "Launch Film & Motion Studio"),
    ("Panoply Studio", "https://panoply.co.uk", "3D Direction & VFX Studio"),
    ("Aixsponza", "https://aixsponza.com", "3D Animation & VFX Studio"),
    ("Zeitguised", "https://zeitguised.com", "Procedural Art & 3D Studio"),
    ("Woodblock TV", "https://woodblock.tv", "Animation & Creative Direction"),
    ("Caviar TV", "https://caviar.tv", "Commercial & Visual Production"),
    ("State Design", "https://statedesign.tv", "Motion & Brand Design Studio"),
    ("Koto Studio", "https://koto.studio", "Brand & Motion Systems"),
    ("Instrument", "https://www.instrument.com", "Digital Brand & Creative Tech"),
    ("Active Theory", "https://activetheory.net", "Interactive WebGL & 3D Studio"),
    ("Resn", "https://resn.co.nz", "Interactive 3D Digital Agency"),
    ("Monopo", "https://monopo.co.jp", "Creative & Motion Production"),
    ("Media.Monks", "https://www.mediamonks.com", "Digital Content & VFX Production"),
    ("The Mill", "https://www.themill.com", "Global VFX & Design Studio"),
    ("Psyop", "https://www.psyop.com", "Animation & VFX Studio"),
    ("Brand New School", "https://brandnewschool.com", "Motion Design & Creative Studio"),
    ("Elastic TV", "https://elastic.tv", "Title Design & 3D VFX Studio"),
    ("Imaginary Forces", "https://imaginaryforces.com", "Design & Main Title Studio"),
    ("Luma Pictures", "https://lumapictures.com", "VFX & Visual Production"),
    ("Framestore", "https://www.framestore.com", "VFX & Immersive Studio"),
    ("Studio Dumbar", "https://studiodumbar.com", "Visual Identity & Motion Studio"),
]

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
BAD_SUBSTR = ("wixpress", "sentry", "example.com", "yourdomain", ".png", ".jpg", ".svg", ".webp", "noreply", "no-reply", "privacy@", "gdpr@", "dmca@", "abuse@", "careers@", "jobs@")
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
    with sqlite3.connect(CRM_DB) as con:
        existing_emails = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        existing_cos = {r[0].lower() for r in con.execute("SELECT company FROM prospects WHERE company IS NOT NULL").fetchall()}
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]

    to_scan = [t for t in TARGETS if t[0].lower() not in existing_cos]
    print(f"[WAVE 4 HARVESTER] Scanning {len(to_scan)} VFX/3D/Brand studios concurrently (8 threads)...")
    hits = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(scan_agency, to_scan):
            if res and res["email"].lower() not in existing_emails:
                hits.append(res)
                existing_emails.add(res["email"].lower())
                print(f"  [+MX OK] {res['company']:20s} | {res['email']} ({res['niche']})")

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
                "source": "wave4_vfx_harvester",
            }
            use_cols = [c for c in rec if c in cols]
            con.execute(f"INSERT INTO prospects ({','.join(use_cols)}) VALUES ({','.join(['?']*len(use_cols))})", [rec[c] for c in use_cols])
            inserted += 1
        total_q = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
        total_all = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]

    print(f"[WAVE 4 COMPLETE] +{inserted} new MX-verified studios -> QUEUED_B2B={total_q} (~{round(total_q/5, 1)} days runway) | Total CRM={total_all}")


if __name__ == "__main__":
    main()