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
    ("Buck Design", "https://buck.co", "3D/Motion Studio"),
    ("Giant Ant", "https://www.giantant.ca", "Animation & Motion Studio"),
    ("Ordinary Folk", "https://www.ordinaryfolk.co", "Motion Design Studio"),
    ("Gunner", "https://www.gunner.work", "Animation & Illustration Studio"),
    ("Oddfellows", "https://oddfellows.tv", "Creative Direction & Motion"),
    ("Cub Studio", "https://www.cubstudio.com", "2D/3D Animation Studio"),
    ("Animade", "https://animade.tv", "Character & Motion Studio"),
    ("Mowe Studio", "https://mowe.studio", "Motion Design Agency"),
    ("BluBlu Studios", "https://www.blublustudios.com", "Explainer & Animation Studio"),
    ("Sandwich Video", "https://sandwich.co", "Tech Video Production"),
    ("Epipheo", "https://epipheo.com", "SaaS Explainer Studio"),
    ("Demo Duck", "https://demoduck.com", "B2B Video Agency"),
    ("Explain Ninja", "https://explain.ninja", "SaaS Animation Studio"),
    ("Breadnbeyond", "https://breadnbeyond.com", "Explainer Video Agency"),
    ("Wyzowl", "https://www.wyzowl.com", "Video Marketing Studio"),
    ("Lower Street", "https://lowerstreet.co", "Branded Podcast Agency"),
    ("Quill Podcasting", "https://www.quillpodcasting.com", "B2B Podcast Agency"),
    ("Sweet Fish Media", "https://sweetfishmedia.com", "B2B Podcast Production"),
    ("JAR Audio", "https://jaraudio.com", "Branded Podcast Studio"),
    ("Tendril Studio", "https://tendril.ca", "3D Visual & Motion Studio"),
    ("FutureDeluxe", "https://futuredeluxe.com", "Experimental 3D/VFX Studio"),
    ("Hornet Inc", "https://hellohornet.com", "Animation Production House"),
    ("ManvsMachine", "https://mvsm.com", "3D & Design Studio"),
    ("Fray Studio", "https://fraystudio.com", "Visual Design & Projection"),
    ("Not To Scale", "https://nottoscale.tv", "Animation Production Studio"),
    ("Golden Wolf", "https://goldenwolf.tv", "Motion & Visual Studio"),
    ("Bantam TV", "https://bantam.tv", "Motion Design Studio"),
    ("Verstiuk Production", "https://verstiuk.com", "3D Motion Agency"),
    ("Lemonlight", "https://www.lemonlight.com", "Scaled Video Production"),
    ("Gisteo", "https://gisteo.com", "Explainer Video Studio"),
]

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
BAD_SUBSTR = ("wixpress", "sentry", "example.com", "yourdomain", ".png", ".jpg", ".svg", ".webp", "noreply", "no-reply", "privacy@", "gdpr@", "dmca@", "abuse@", "support@cloudflare")
PREF_PREFIX = ("hello@", "hi@", "info@", "newbiz@", "sales@", "contact@", "studio@", "hey@", "business@", "team@", "projects@")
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
    found = set()
    for suffix in ("", "/contact", "/contact-us", "/about"):
        try:
            r = requests.get(base_url.rstrip("/") + suffix, headers=HEADERS, timeout=6)
            if r.status_code != 200:
                continue
            for m in EMAIL_RE.findall(r.text):
                em = m.lower().strip(".")
                if any(b in em for b in BAD_SUBSTR) or len(em) > 64:
                    continue
                if domain.split(".")[0] in em.split("@")[-1]:
                    found.add(em)
        except Exception:
            continue
        if found:
            break
    if not found:
        return None
    ordered = sorted(found, key=lambda e: (0 if any(e.startswith(p) for p in PREF_PREFIX) else 1, len(e)))
    best = ordered[0]
    em_domain = best.split("@")[-1]
    if not has_mx(em_domain):
        return None
    return {"company": name, "email": best, "site": base_url, "niche": niche}


def main():
    if not os.path.exists(CRM_DB):
        print("[ERR] pronode_crm.db missing")
        return

    with sqlite3.connect(CRM_DB) as con:
        existing_emails = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        existing_cos = {r[0].lower() for r in con.execute("SELECT company FROM prospects WHERE company IS NOT NULL").fetchall()}
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]

    to_scan = [t for t in TARGETS if t[0].lower() not in existing_cos]
    print(f"[WAVE 3 HARVESTER] Scanning {len(to_scan)} multi-vertical studios concurrently (8 threads)...")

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
                "contact": "Production Team",
                "email": h["email"],
                "stage": "QUEUED_B2B",
                "notes": f"{h['niche']} | Ideal fit: Turnkey 4D/5D VFX & Creator Stack ($1,500) | Site: {h['site']}",
                "followup_count": 0,
                "created_utc": now_iso,
                "updated_utc": now_iso,
                "website": h["site"],
                "source": "wave3_multivertical_harvester",
            }
            use_cols = [c for c in rec if c in cols]
            q = f"INSERT INTO prospects ({','.join(use_cols)}) VALUES ({','.join(['?']*len(use_cols))})"
            con.execute(q, [rec[c] for c in use_cols])
            inserted += 1
        total_q = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
        total_all = con.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]

    print(f"[WAVE 3 COMPLETE] +{inserted} new MX-verified studios added -> QUEUED_B2B={total_q} | Total CRM={total_all}")


if __name__ == "__main__":
    main()