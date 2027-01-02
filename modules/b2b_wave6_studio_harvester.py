import concurrent.futures
import os
import re
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urljoin
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BAD_DOM = ("sentry.io", "wixpress.com", "example.com", "schema.org", "w3.org", "googleapis.com", "facebook.com", "instagram.com", "twitter.com", "linkedin.com")
BAD_EXT = (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".css", ".js")

STUDIOS = [
    ("Ordinary Folk", "https://www.ordinaryfolk.co"),
    ("Gunner", "https://www.gunner.work"),
    ("Giant Ant", "https://www.giantant.ca"),
    ("Oddfellows", "https://oddfellows.tv"),
    ("Buck", "https://buck.co"),
    ("Ravie", "https://ravie.co"),
    ("ManvsMachine", "https://mvsm.com"),
    ("FutureDeluxe", "https://futuredeluxe.com"),
    ("Tendril", "https://tendril.studio"),
    ("Imaginary Forces", "https://imaginaryforces.com"),
    ("Golden Wolf", "https://goldenwolf.tv"),
    ("Cub Studio", "https://cubstudio.com"),
    ("Animade", "https://animade.tv"),
    ("Niceshit Studio", "https://niceshit.tv"),
    ("Blur Studio", "https://www.blur.com"),
    ("Elastic", "https://elastic.tv"),
    ("Mighty Nice", "https://mightynice.com.au"),
    ("Riot Creative", "https://riotcreative.com"),
    ("Hornet", "https://hornetinc.com"),
    ("Psyop", "https://www.psyop.com"),
    ("Lobo", "https://lobo.cx"),
    ("PlusOne", "https://plusoneamsterdam.com"),
    ("Koto Studio", "https://koto.studio"),
    ("Pentagram", "https://www.pentagram.com"),
    ("Studio Dumbar", "https://studiodumbar.com"),
    ("DIA Studio", "https://dia.tv"),
    ("Gander", "https://takeagander.com"),
    ("VeracityColab", "https://www.veracitycolab.com"),
    ("Thinkmojo Studio", "https://www.thinkmojo.com"),
    ("Demo Duck", "https://demoduck.com"),
    ("Sandwich Video", "https://sandwich.co"),
    ("Wyzowl", "https://www.wyzowl.com"),
    ("Explain Ninja", "https://explain.ninja"),
    ("Pigeon Studio", "https://studiopigeon.com"),
    ("Yans Media", "https://www.yansmedia.com"),
    ("Bodega Studios", "https://bodegastudios.com"),
    ("Sibling Rivalry", "https://siblingrivalry.com"),
    ("State Design", "https://statedesign.tv"),
    ("Block & Tackle", "https://www.blockandtackle.tv"),
    ("Sarofsky", "https://www.sarofsky.com"),
]


def scan_one(pair):
    name, url = pair
    hdrs = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) OracleSystems-LeadCheck/1.0"}
    found = []
    for path in ("", "/contact", "/contact-us", "/about", "/info"):
        try:
            r = requests.get(urljoin(url.rstrip("/") + "/", path.lstrip("/")), headers=hdrs, timeout=6)
            if r.status_code != 200:
                continue
            for m in EMAIL_RE.findall(r.text):
                low = m.lower()
                if any(low.endswith(x) for x in BAD_EXT) or any(bd in low for bd in BAD_DOM):
                    continue
                if low.startswith(("noreply", "no-reply", "privacy", "legal", "jobs@", "careers@", "press@", "pr@")):
                    continue
                found.append(low)
            if found:
                break
        except Exception:
            continue
    if not found:
        return (name, "")
    for pref in ("newbiz@", "hello@", "hi@", "info@", "contact@", "studio@", "sales@", "work@", "inquiries@"):
        for em in found:
            if em.startswith(pref):
                return (name, em)
    return (name, found[0])


def main():
    print("=" * 78)
    print(f" WAVE 6 AUTONOMOUS STUDIO HARVESTER ({len(STUDIOS)} Boutique VFX/Motion Studios)")
    print("=" * 78)
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        existing_cos = {str(r[0] or "").strip().lower() for r in con.execute("SELECT company FROM prospects").fetchall()}
        to_scan = [s for s in STUDIOS if s[0].lower() not in existing_cos]
        added = 0
        now_iso = datetime.now(timezone.utc).isoformat()

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for name, em in ex.map(scan_one, to_scan):
                if not em or em in existing:
                    continue
                if "updated_utc" in cols:
                    con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)", (name, em, now_iso))
                else:
                    con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')", (name, em))
                existing.add(em)
                added += 1
                print(f"  [QUEUED+] {name:<24} -> {em}")
        con.commit()
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
    print("-" * 78)
    print(f"  [WAVE 6 DONE] Added={added} fresh public studio email(s) | CRM_Stages={stages}")
    print("=" * 78)


if __name__ == "__main__":
    main()
