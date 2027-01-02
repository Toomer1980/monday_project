import concurrent.futures
import os
import py_compile
import re
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urljoin
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
CLOSER_FP = os.path.join(ROOT, "modules", "b2b_auto_closer_443.py")
COG_FP = os.path.join(ROOT, "modules", "sovereign_cognitive_agent.py")
START_FP = os.path.join(ROOT, "modules", "start_and_verify_8010.py")
DISP_FP = os.path.join(ROOT, "modules", "dispatch_untouched_b2b.py")
NOW_ISO = datetime.now(timezone.utc).isoformat()

print("\n" + "=" * 80)
print(" [4/5] B2B NOREPLY/BOUNCE FIX + BANDIT QUALITY LOCK + WAVE 7 STUDIO HARVESTER")
print("=" * 80)

# A. Clean bounced Riot Creative + Gander auto-responder rows in CRM
if os.path.exists(CRM_DB):
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        for em, st in [
            ("ally.grant@itv.com", "BOUNCED"),
            ("hello@takeagander.com", "CONTACTED"),
            ("hello+noreply@takeagander.com", "DO_NOT_CONTACT"),
        ]:
            if "updated_utc" in cols:
                n = con.execute("UPDATE prospects SET stage=?, updated_utc=? WHERE LOWER(email)=?", (st, NOW_ISO, em)).rowcount
            else:
                n = con.execute("UPDATE prospects SET stage=? WHERE LOWER(email)=?", (st, em)).rowcount
            print(f"  [CRM CLEAN] {em:<32} -> {st:<15} (rows={n})")
        con.commit()

# B. Harden b2b_auto_closer_443.py to block noreply/+noreply senders & "automatic response"
if os.path.exists(CLOSER_FP):
    src = open(CLOSER_FP, encoding="utf-8-sig").read()
    changed = False
    if '"automatic response"' not in src and '"automatic reply"' in src:
        src = src.replace('"automatic reply"', '"automatic reply", "automatic response", "thanks for reaching out", "be in touch as soon as we can", "noreply", "no-reply"')
        changed = True
    # Also guard sender address containing noreply / no-reply / mailer-daemon
    if "noreply" not in src.lower() or "+noreply" not in src.lower():
        src = src.replace('if not sender:', 'if not sender or any(nb in sender.lower() for nb in ("noreply", "no-reply", "+noreply", "mailer-daemon", "donotreply")):')
        changed = True
    if changed:
        with open(CLOSER_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(CLOSER_FP, doraise=True)
        print("  [PATCHED] b2b_auto_closer_443.py -> blocks noreply/+noreply & automatic responses.")

# C. Upgrade dispatch_untouched_b2b.py to pitch BOTH $499 Commercial Pack AND $2,500 Bespoke Cinema Suite
if os.path.exists(DISP_FP):
    dsrc = open(DISP_FP, encoding="utf-8-sig").read()
    if "bespoke_4k_cinema_suite" not in dsrc:
        dsrc = dsrc.replace(
            'f"- Studio Commercial 4K VFX Pack ($499, full client rights): {CATALOG_499}\\n\\n"',
            'f"- Studio Commercial 4K VFX Pack ($499, full client rights): {CATALOG_499}\\n"\n'
            '                "- Bespoke 4K Cinema Master Suite ($2,500, custom brand colors + stems): https://sovereigncore-gateway.onrender.com/catalog?sku=bespoke_4k_cinema_suite&src=b2b_w7\\n\\n"',
        )
        with open(DISP_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(dsrc)
        py_compile.compile(DISP_FP, doraise=True)
        print("  [UPGRADED] dispatch_untouched_b2b.py -> pitches $49 / $499 / $2,500 luxury value ladder.")

# D. Prevent Cognitive Bandit from shortening articulated titles below 38 chars
if os.path.exists(COG_FP):
    csrc = open(COG_FP, encoding="utf-8-sig").read()
    if "if 16 <= len(txt) <= 85" in csrc:
        csrc = csrc.replace("if 16 <= len(txt) <= 85", "if 38 <= len(txt) <= 88")
        with open(COG_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(csrc)
        py_compile.compile(COG_FP, doraise=True)
        print("  [PATCHED] sovereign_cognitive_agent.py -> Bandit requires >=38 char articulated titles.")

# E. Update start_and_verify_8010.py so 4KHero checks for V4 (as well as V2)
if os.path.exists(START_FP):
    ssrc = open(START_FP, encoding="utf-8-sig").read()
    if "SOVEREIGN_VISUAL_UPGRADE_V2" in ssrc and "SOVEREIGN_VISUAL_UPGRADE_V4" not in ssrc:
        ssrc = ssrc.replace('"SOVEREIGN_VISUAL_UPGRADE_V2"', '"SOVEREIGN_VISUAL_UPGRADE_V4"')
        with open(START_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(ssrc)
        print("  [PATCHED] start_and_verify_8010.py -> verifies SOVEREIGN_VISUAL_UPGRADE_V4.")

# F. Wave 7 Autonomous Studio Harvester (Refills fresh QUEUED_B2B boutique studios)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BAD_DOM = ("sentry.io", "wixpress.com", "example.com", "schema.org", "w3.org", "googleapis.com", "facebook.com", "instagram.com", "twitter.com", "linkedin.com", "itv.com")
BAD_EXT = (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".css", ".js")

WAVE7_STUDIOS = [
    ("Frame.io Partners / Thinklab", "https://www.methodstudios.com"),
    ("Luma Pictures", "https://www.lumapictures.com"),
    ("MPC Studio", "https://www.moving-picture.com"),
    ("The Mill", "https://www.themill.com"),
    ("A52 VFX", "https://www.a52.com"),
    ("Carbon VFX", "https://www.carbonvfx.com"),
    ("Blacksmith VFX", "https://blacksmith.tv"),
    ("Parliament VFX", "https://www.parliamentvfx.com"),
    ("Prologue Films", "https://prologue.com"),
    ("Perception NYC", "https://experienceperception.com"),
    ("Cantina Creative", "https://www.cantinacreative.com"),
    ("Elastic Design", "https://a52.com"),
    ("Mackevision", "https://www.mackevision.com"),
    ("Glassworks VFX", "https://www.glassworksvfx.com"),
    ("Time Based Arts", "https://time-based-arts.com"),
    ("Electric Theatre Collective", "https://electrictheatre.tv"),
    ("Untold Studios", "https://untoldstudios.tv"),
    ("Coffee & TV", "https://coffeeand.tv"),
    ("1920 VFX", "https://1920vfx.com"),
    ("Goodbye Kansas", "https://goodbyekansasstudios.com"),
    ("Axis Studios", "https://axisstudiosgroup.com"),
    ("Blur Motion", "https://www.digitaldomain.com"),
    ("Zoic Studios", "https://www.zoicstudios.com"),
    ("FuseFX", "https://fusefx.com"),
    ("Ingenious Studios", "https://www.ingeniousstudios.com"),
    ("Stargate Studios", "https://stargatestudios.net"),
    ("Encore VFX", "https://www.encorepost.com"),
    ("Important Looking Pirates", "https://www.ilpvfx.com"),
    ("Ghost VFX", "https://ghostvfx.com"),
    ("Rise FX", "https://www.risefx.com"),
    ("Trixter", "https://www.trixter.de"),
    ("Scanline VFX", "https://www.scanlinevfx.com"),
    ("Image Engine", "https://image-engine.com"),
    ("Cinesite", "https://www.cinesite.com"),
    ("Rodeo FX", "https://www.rodeofx.com"),
    ("Hybride", "https://www.hybride.com"),
    ("Folk VFX", "https://folkvfx.com"),
    ("Mr. X VFX", "https://www.mrxfx.com"),
    ("Soho VFX", "https://sohovfx.com"),
    ("SpinVFX", "https://www.spinvfx.com"),
    ("DNEG", "https://www.dneg.com"),
    ("Framestore", "https://www.framestore.com"),
    ("Outpost VFX", "https://www.outpost-vfx.com"),
    ("BlueBolt", "https://www.blue-bolt.com"),
    ("Union VFX", "https://www.unionvfx.com"),
    ("One of Us", "https://www.weareoneofus.com"),
    ("Cinderlook", "https://cinderlook.com"),
    ("Mighty Studios", "https://mightystudios.com"),
    ("Mograph Studio", "https://www.weareinstrument.com"),
    ("Active Theory", "https://activetheory.net"),
]


def scan_site(pair):
    name, url = pair
    hdrs = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) OracleSystems-LeadCheck/1.0"}
    found = []
    for path in ("", "/contact", "/contact-us", "/about", "/inquiries"):
        try:
            r = requests.get(urljoin(url.rstrip("/") + "/", path.lstrip("/")), headers=hdrs, timeout=6)
            if r.status_code != 200:
                continue
            for m in EMAIL_RE.findall(r.text):
                low = m.lower()
                if any(low.endswith(x) for x in BAD_EXT) or any(bd in low for bd in BAD_DOM):
                    continue
                if low.startswith(("noreply", "no-reply", "privacy", "legal", "jobs@", "careers@", "press@", "pr@", "hr@", "recruit")):
                    continue
                found.append(low)
            if found:
                break
        except Exception:
            continue
    if not found:
        return (name, "")
    for pref in ("newbiz@", "hello@", "hi@", "info@", "contact@", "inquiries@", "sales@", "studio@", "business@"):
        for em in found:
            if em.startswith(pref):
                return (name, em)
    return (name, found[0])


with sqlite3.connect(CRM_DB) as con:
    cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
    existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
    existing_cos = {str(r[0] or "").strip().lower() for r in con.execute("SELECT company FROM prospects").fetchall()}
    to_scan = [s for s in WAVE7_STUDIOS if s[0].lower() not in existing_cos]
    added = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for name, em in ex.map(scan_site, to_scan):
            if not em or em in existing:
                continue
            if "updated_utc" in cols:
                con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)", (name, em, NOW_ISO))
            else:
                con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')", (name, em))
            existing.add(em)
            added += 1
            print(f"  [WAVE 7 QUEUED+] {name:<28} -> {em}")
    con.commit()
    stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

print(f"  [WAVE 7 SUMMARY] Added={added} fresh VFX/motion studios | CRM_Stages={stages}")
