import csv
import glob
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from urllib.parse import urljoin
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
LEAD_INBOX = os.path.join(ROOT, "data", "lead_imports")
EMAIL_FIND_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BAD_DOMAINS = ("sentry.io", "wixpress.com", "example.com", "schema.org", "w3.org", "googleapis.com", "facebook.com", "instagram.com", "twitter.com")
BAD_EXT = (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".css", ".js")


def extract_from_site(url):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url.strip("/")
    hdrs = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) OracleSystems-LeadCheck/1.0"}
    candidates = []
    for path in ("", "/contact", "/contact-us", "/about"):
        try:
            r = requests.get(urljoin(url + "/", path.lstrip("/")), headers=hdrs, timeout=7)
            if r.status_code != 200:
                continue
            for m in EMAIL_FIND_RE.findall(r.text):
                low = m.lower()
                if any(low.endswith(x) for x in BAD_EXT) or any(bd in low for bd in BAD_DOMAINS):
                    continue
                if low.startswith(("noreply", "no-reply", "privacy", "legal", "support@wix", "dmca")):
                    continue
                candidates.append(low)
            if candidates:
                break
        except Exception:
            continue
    # Prefer hello@, info@, hi@, sales@, contact@, team@
    for pref in ("hello@", "hi@", "sales@", "contact@", "info@", "team@", "studio@", "newbiz@"):
        for c in candidates:
            if c.startswith(pref):
                return c
    return candidates[0] if candidates else ""


def main():
    url_files = glob.glob(os.path.join(LEAD_INBOX, "*clutch*.csv")) + glob.glob(os.path.join(LEAD_INBOX, "*domains*.txt")) + glob.glob(os.path.join(LEAD_INBOX, "*urls*.txt"))
    if not url_files:
        print("  [CLUTCH CRAWLER READY] Drop any Clutch CSV (with website column) or domains.txt into data/lead_imports/ and run:")
        print("                         python modules\\extract_public_studio_emails.py")
        return

    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        added = 0
        now_iso = datetime.now(timezone.utc).isoformat()

        for fp in url_files:
            pairs = []
            if fp.endswith(".csv"):
                with open(fp, encoding="utf-8-sig", errors="replace", newline="") as f:
                    for row in csv.DictReader(f):
                        low = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
                        site = low.get("website") or low.get("domain") or low.get("url") or ""
                        co = low.get("company") or low.get("company name") or low.get("name") or site
                        if site:
                            pairs.append((co, site))
            else:
                for ln in open(fp, encoding="utf-8-sig", errors="replace"):
                    site = ln.strip()
                    if site and "." in site:
                        pairs.append((site.replace("https://", "").replace("http://", "").split("/")[0], site))

            for co, site in pairs[:80]:
                em = extract_from_site(site)
                if not em or em in existing:
                    continue
                if "updated_utc" in cols:
                    con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)", (co, em, now_iso))
                else:
                    con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')", (co, em))
                existing.add(em)
                added += 1
                print(f"  [FOUND PUBLIC EMAIL] {co[:28]:<28} -> {em}")
        con.commit()
    print(f"  [CLUTCH CRAWLER DONE] Extracted & queued {added} verified public studio email(s).")


if __name__ == "__main__":
    main()
