import os
import re
import sqlite3
import subprocess
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
SKIP_DOMAINS = (
    "apollo.io", "example.com", "sentry.io", "wixpress.com", "schema.org",
    "w3.org", "googleapis.com", "shopify.com", "printify.com", "onrender.com",
)
SKIP_EXACT = {
    "toomer1980@gmail.com",
    "ttoomer1027@gmail.com",
    "ttoomer1027@hotmail.com",
    "rajan@kometmedia.com",
    "office@focuspocusmedia.com",
    "ally.grant@itv.com",
}
FREE_DOMAINS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "me.com", "aol.com"}


def read_clipboard():
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        return out.decode("utf-8", errors="replace")
    except Exception:
        return ""


def company_from_email(em):
    dom = em.split("@", 1)[1].lower()
    if dom in FREE_DOMAINS:
        return em.split("@", 1)[0].replace(".", " ").replace("_", " ").title()
    root = dom.split(".")[0]
    return re.sub(r"[-_]+", " ", root).title()


def main():
    print("=" * 78)
    print(" APOLLO CLIPBOARD LEAD EXTRACTOR (BYPASSES FREE-TIER CSV PAYWALL)")
    print("=" * 78)
    raw = read_clipboard()
    found = []
    seen = set()
    for m in EMAIL_RE.findall(raw):
        low = m.strip().lower()
        if low in seen or low in SKIP_EXACT:
            continue
        if any(bad in low for bad in SKIP_DOMAINS):
            continue
        if low.startswith(("noreply", "no-reply", "donotreply", "privacy", "legal", "support@")) or "+noreply" in low:
            continue
        seen.add(low)
        found.append(low)

    if not found:
        print("  [CLIPBOARD] No external studio emails on clipboard (checking Downloads CSV next).")
        return

    now_iso = datetime.now(timezone.utc).isoformat()
    added = 0
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        for em in found:
            if em in existing:
                continue
            co = company_from_email(em)
            if "updated_utc" in cols:
                con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)", (co, em, now_iso))
            else:
                con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')", (co, em))
            existing.add(em)
            added += 1
            print(f"  [CLIPBOARD QUEUED+] {co:<24} -> {em}")
        con.commit()
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
    print("-" * 78)
    print(f"  [DONE] ClipboardFound={len(found)} | NewlyQueued={added} | CRM_Stages={stages}")
    print("=" * 78)


if __name__ == "__main__":
    main()
