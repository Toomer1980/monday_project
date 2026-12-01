import argparse
import json
import os
import py_compile
import random
import re
import smtplib
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "config", "revenue_streams_100_catalog.json")
LEARNING_DB = os.path.join(BASE_DIR, "data", "stream_learning_engine.db")
ORDERS_DB = os.path.join(BASE_DIR, "data", "stream_orders.db")
CRM_DB = os.path.join(BASE_DIR, "data", "pronode_crm.db")
B2B_JSON = os.path.join(BASE_DIR, "data", "verified_b2b_agency_leads.json")
PITCH_DIR = os.path.join(BASE_DIR, "deliverables", "autonomous_pitches")
PROMO_DIR = os.path.join(BASE_DIR, "deliverables", "promo_packs")
REPORT_PATH = os.path.join(BASE_DIR, "reports", "autonomous_100streams_status.json")
PID_FILE = os.path.join(BASE_DIR, "logs", "autonomous_engine.pid")
EXTRA_ENV_PATHS = [r"C:\Users\toome\LocalAI_Core\.env"]

SERVICES = [
    {"name": "ollama", "url": "http://127.0.0.1:11434/api/tags", "script": None, "cmd": ["ollama", "serve"]},
    {"name": "sovereign_daemon", "url": "http://127.0.0.1:8000/api/health", "script": os.path.join(BASE_DIR, "sovereign_daemon.py"), "cmd": [sys.executable, os.path.join(BASE_DIR, "sovereign_daemon.py")]},
    {"name": "monday_holo_entity", "url": "http://127.0.0.1:8008/api/entity/status", "script": os.path.join(BASE_DIR, "modules", "monday_holo_entity.py"), "cmd": [sys.executable, os.path.join(BASE_DIR, "modules", "monday_holo_entity.py")]},
    {"name": "revenue_streams_hub", "url": "http://127.0.0.1:8010/api/streams/status", "script": os.path.join(BASE_DIR, "modules", "local_100stream_hub.py"), "cmd": [sys.executable, os.path.join(BASE_DIR, "modules", "local_100stream_hub.py")]},
]

TOUCH_COOLDOWN_DAYS = {0: 0, 1: 3, 2: 4, 3: 7}
MAX_LIVE_EMAILS_PER_DAY = 15


def load_env(key_names):
    for k in key_names:
        v = os.environ.get(k, "").strip()
        if v:
            return v
    for fp in [os.path.join(BASE_DIR, ".env")] + [p for p in EXTRA_ENV_PATHS if os.path.exists(p)]:
        if not os.path.exists(fp):
            continue
        for ln in open(fp, encoding="utf-8-sig", errors="replace").read().splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            if k.strip() in key_names:
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    return ""



# === RENDER_KEEPALIVE_V41 ===
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"

def check_render_cloud_gateway() -> dict:
    try:
        r = requests.get(f"{RENDER_BASE}/api/streams/status", timeout=15)
        if r.status_code == 200:
            j = r.json()
            return {
                "reachable": True,
                "url": f"{RENDER_BASE}/catalog",
                "version": j.get("version"),
                "streams_count": j.get("streams_count"),
                "stripe_key_mode": j.get("stripe_key_mode"),
            }
        return {"reachable": False, "http_status": r.status_code}
    except Exception as ex:
        return {"reachable": False, "error": str(ex)[:140]}
# === END_RENDER_KEEPALIVE_V41 ===

def get_public_url() -> str:
    # Prefer permanent 24/7 Render cloud gateway once LIVE Stripe is active there
    cloud = check_render_cloud_gateway()
    if cloud.get("reachable") and cloud.get("stripe_key_mode") == "LIVE":
        return RENDER_BASE
    url_re = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:/[^\s]*)?$")
    for rel in ("CURRENT_STORE_URL.txt", "config/public_url.txt"):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            u = open(fp, encoding="utf-8-sig", errors="replace").read().strip().rstrip("/")
            if url_re.match(u):
                return re.sub(r"/(?:store|catalog|portal|dashboard)$", "", u)
    return RENDER_BASE


def acquire_pid_lock() -> bool:
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    if os.path.exists(PID_FILE):
        try:
            old_pid = int(open(PID_FILE).read().strip())
            if old_pid != os.getpid():
                os.kill(old_pid, 0)
                return False
        except Exception:
            pass
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    return True


def self_heal_services() -> dict:
    status = {}
    for svc in SERVICES:
        name = svc["name"]
        try:
            r = requests.get(svc["url"], timeout=2.5)
            if r.status_code == 200:
                status[name] = "HEALTHY"
                continue
        except Exception:
            pass

        script = svc["script"]
        if script:
            if not os.path.exists(script):
                status[name] = "MISSING_SCRIPT"
                continue
            try:
                py_compile.compile(script, doraise=True)
            except Exception as ex:
                status[name] = f"SYNTAX_BLOCKED:{ex}"
                continue
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.Popen(svc["cmd"], cwd=BASE_DIR, creationflags=flags)
            status[name] = "RESTARTED"
        except Exception as ex:
            status[name] = f"RESTART_ERR:{ex}"
    return status


def run_bandit_learning_pass(catalog: dict) -> list:
    now = datetime.now(timezone.utc).isoformat()
    os.makedirs(os.path.dirname(LEARNING_DB), exist_ok=True)
    con = sqlite3.connect(LEARNING_DB)
    con.row_factory = sqlite3.Row
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS stream_bandit (
            sku TEXT PRIMARY KEY,
            wave TEXT NOT NULL,
            impressions INTEGER NOT NULL DEFAULT 0,
            clicks INTEGER NOT NULL DEFAULT 0,
            pitches_sent INTEGER NOT NULL DEFAULT 0,
            replies INTEGER NOT NULL DEFAULT 0,
            checkouts_started INTEGER NOT NULL DEFAULT 0,
            paid_orders INTEGER NOT NULL DEFAULT 0,
            net_usd REAL NOT NULL DEFAULT 0.0,
            alpha REAL NOT NULL DEFAULT 1.5,
            beta REAL NOT NULL DEFAULT 1.5,
            last_score REAL NOT NULL DEFAULT 0.5,
            updated_utc TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS outreach_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prospect_key TEXT NOT NULL UNIQUE,
            company TEXT NOT NULL,
            email TEXT NOT NULL,
            sku TEXT NOT NULL,
            touch_stage INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'QUEUED',
            last_touch_utc TEXT,
            next_touch_utc TEXT,
            last_draft_file TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS engine_cycles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts_utc TEXT NOT NULL,
            summary_json TEXT NOT NULL
        );
        """
    )

    for s in catalog.get("streams", []):
        con.execute(
            "INSERT OR IGNORE INTO stream_bandit (sku, wave, updated_utc) VALUES (?, ?, ?)",
            (s["sku"], s.get("wave", "WAVE_1_19"), now),
        )

    # Reconcile real verified paid orders from stream_orders.db
    if os.path.exists(ORDERS_DB):
        try:
            with sqlite3.connect(ORDERS_DB) as ocon:
                rows = ocon.execute(
                    "SELECT sku, COUNT(*), COALESCE(SUM(amount_cents),0) FROM orders WHERE payment_status='paid' GROUP BY sku"
                ).fetchall()
            for sku, cnt, cents in rows:
                con.execute(
                    "UPDATE stream_bandit SET paid_orders=MAX(paid_orders, ?), net_usd=MAX(net_usd, ?) WHERE sku=?",
                    (cnt, round(cents / 100.0, 2), sku),
                )
        except Exception:
            pass

    # Thompson Sampling pass across all 100 streams (Balances Exploration + Exploitation)
    scored = []
    for r in con.execute("SELECT * FROM stream_bandit").fetchall():
        alpha = max(1.0, 1.5 + r["clicks"] * 0.20 + r["replies"] * 1.5 + r["checkouts_started"] * 0.8 + r["paid_orders"] * 6.0 + min(r["net_usd"] / 500.0, 25.0))
        beta = max(1.0, 1.5 + max(0, r["impressions"] - r["clicks"]) * 0.03 + max(0, r["pitches_sent"] - r["replies"]) * 0.08)
        sample = round(random.betavariate(alpha, beta), 4)
        con.execute(
            "UPDATE stream_bandit SET alpha=?, beta=?, last_score=?, updated_utc=? WHERE sku=?",
            (round(alpha, 3), round(beta, 3), sample, now, r["sku"]),
        )
        scored.append({"sku": r["sku"], "wave": r["wave"], "score": sample, "paid_orders": r["paid_orders"], "net_usd": r["net_usd"]})

    con.commit()
    con.close()
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored


def load_prospects() -> list:
    prospects = []
    seen = set()
    if os.path.exists(CRM_DB):
        try:
            with sqlite3.connect(CRM_DB) as con:
                con.row_factory = sqlite3.Row
                for r in con.execute("SELECT company, email, notes, stage FROM prospects").fetchall():
                    em = (r["email"] or "").strip().lower()
                    if em and "@" in em and em != "toomer1980@gmail.com" and em not in seen:
                        seen.add(em)
                        prospects.append({"company": r["company"] or "Partner", "email": em, "notes": r["notes"] or "", "stage": r["stage"] or ""})
        except Exception:
            pass

    if os.path.exists(B2B_JSON):
        try:
            obj = json.load(open(B2B_JSON, encoding="utf-8-sig", errors="replace"))
            for lead in (obj.get("direct_email_leads") or []):
                em = (lead.get("email") or lead.get("direct_email") or "").strip().lower()
                if em and "@" in em and em not in seen:
                    seen.add(em)
                    prospects.append({
                        "company": lead.get("agency") or lead.get("name") or lead.get("company") or "Agency Partner",
                        "email": em,
                        "notes": str(lead.get("niche") or lead.get("website") or ""),
                        "stage": "NEW",
                    })
        except Exception:
            pass
    return prospects


def pick_best_stream_for_prospect(prospect: dict, catalog_by_sku: dict, ranked: list) -> dict:
    blob = (prospect.get("company", "") + " " + prospect.get("notes", "")).lower()
    if any(k in blob for k in ("animat", "video", "reel", "motion", "studio", "media")):
        return catalog_by_sku.get("animation_studio_4d_pack") or catalog_by_sku.get("creator_stack_turnkey")
    if any(k in blob for k in ("law", "legal", "attorney")):
        return catalog_by_sku.get("law_firm_intake_ai")
    if any(k in blob for k in ("dental", "clinic", "med", "spa")):
        return catalog_by_sku.get("medspa_booking_engine")
    if any(k in blob for k in ("real estate", "property", "broker")):
        return catalog_by_sku.get("real_estate_lead_swarm")
    # Otherwise pick from top bandit-ranked B2B/SaaS offers across Waves 1-3
    for r in ranked[:20]:
        item = catalog_by_sku.get(r["sku"])
        if item and item["price_cents"] >= 14900:
            return item
    return list(catalog_by_sku.values())[0]


def maybe_send_smtp(to_email: str, subject: str, body: str) -> bool:
    if load_env(("ENABLE_LIVE_OUTREACH",)) != "1":
        return False
    user = load_env(("SMTP_USER", "GMAIL_USER", "EMAIL_USER"))
    pwd = load_env(("SMTP_PASS", "GMAIL_APP_PASSWORD", "SMTP_PASSWORD"))
    host = load_env(("SMTP_HOST",)) or "smtp.gmail.com"
    port = int(load_env(("SMTP_PORT",)) or "465")
    if not user or not pwd:
        return False
    try:
        msg = EmailMessage()
        msg["From"] = user
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP_SSL(host, port, timeout=15) as srv:
            srv.login(user, pwd)
            srv.send_message(msg)
        return True
    except Exception:
        return False


def run_pitch_and_followup_pass(catalog: dict, ranked: list) -> dict:
    os.makedirs(PITCH_DIR, exist_ok=True)
    cat_map = {s["sku"]: s for s in catalog.get("streams", [])}
    prospects = load_prospects()
    pub = get_public_url()
    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()

    drafts_written = 0
    emails_sent = 0

    with sqlite3.connect(LEARNING_DB) as con:
        con.row_factory = sqlite3.Row
        sent_today = con.execute(
            "SELECT COUNT(*) FROM outreach_log WHERE status='SENT_LIVE' AND last_touch_utc >= ?",
            ((now_dt - timedelta(hours=24)).isoformat(),),
        ).fetchone()[0]

        for p in prospects[:30]:
            pkey = p["email"]
            row = con.execute("SELECT * FROM outreach_log WHERE prospect_key = ?", (pkey,)).fetchone()
            if row:
                stage = int(row["touch_stage"])
                if stage >= 4:
                    continue
                if row["next_touch_utc"] and row["next_touch_utc"] > now_iso:
                    continue
                sku = row["sku"]
                item = cat_map.get(sku) or pick_best_stream_for_prospect(p, cat_map, ranked)
            else:
                stage = 0
                item = pick_best_stream_for_prospect(p, cat_map, ranked)
                sku = item["sku"]

            next_stage = stage + 1
            amt = f"${item['price_cents'] / 100.0:,.2f}" + (f"/{item['interval']}" if item.get("interval") else " one-time")
            subjects = {
                1: f"Turnkey {item['name']} for {p['company']}",
                2: f"Re: Quick 5-min demo of {item['name']} ({p['company']})",
                3: f"Live Stripe + AI Pipeline Blueprint for {p['company']}",
                4: f"Closing the loop — {item['name']} ({amt})",
            }
            subj = subjects.get(next_stage, subjects[1])
            body = (
                f"Hi {p['company']} team,\n\n"
                f"I'm Thomas Toomer II, founder of Oracle Systems LLC. Following up (Touch #{next_stage}) on our "
                f"{item['name']} ({amt}) — {item['desc']}\n\n"
                f"Everything is 100% turnkey with live Stripe checkout and automated onboarding:\n"
                f"{pub}/catalog\n\n"
                "Reply 'DEMO' for a 10-minute walkthrough or click directly to activate.\n\n"
                "Best,\nThomas Toomer II\nOracle Systems LLC\nToomer1980@gmail.com\n"
            )

            safe_co = re.sub(r"[^A-Za-z0-9_-]+", "_", p["company"])[:35]
            draft_fp = os.path.join(PITCH_DIR, f"T{next_stage}_{safe_co}_{sku[:24]}.txt")
            with open(draft_fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(f"TO: {p['email']}\nSUBJECT: {subj}\n\n{body}")
            drafts_written += 1

            status = "DRAFT_QUEUED"
            if sent_today < MAX_LIVE_EMAILS_PER_DAY and maybe_send_smtp(p["email"], subj, body):
                status = "SENT_LIVE"
                emails_sent += 1
                sent_today += 1

            wait_days = TOUCH_COOLDOWN_DAYS.get(next_stage, 7)
            next_touch = (now_dt + timedelta(days=wait_days)).isoformat()
            con.execute(
                """
                INSERT INTO outreach_log (prospect_key, company, email, sku, touch_stage, status, last_touch_utc, next_touch_utc, last_draft_file)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(prospect_key) DO UPDATE SET
                    touch_stage=excluded.touch_stage,
                    status=excluded.status,
                    last_touch_utc=excluded.last_touch_utc,
                    next_touch_utc=excluded.next_touch_utc,
                    last_draft_file=excluded.last_draft_file
                """,
                (pkey, p["company"], p["email"], sku, next_stage, status, now_iso, next_touch, os.path.relpath(draft_fp, BASE_DIR)),
            )
            con.execute("UPDATE stream_bandit SET pitches_sent = pitches_sent + 1 WHERE sku = ?", (sku,))
        con.commit()

    return {"prospects_scanned": len(prospects), "drafts_written": drafts_written, "live_emails_sent": emails_sent}


def generate_self_promo_pack(catalog: dict, ranked: list) -> dict:
    os.makedirs(PROMO_DIR, exist_ok=True)
    cat_map = {s["sku"]: s for s in catalog.get("streams", [])}
    pub = get_public_url()
    top_picks = [cat_map[r["sku"]] for r in ranked[:5] if r["sku"] in cat_map]
    posts = []
    for idx, item in enumerate(top_picks, 1):
        amt = f"${item['price_cents'] / 100.0:,.2f}" + (f"/{item['interval']}" if item.get("interval") else "")
        posts.append({
            "rank": idx,
            "wave": item["wave"],
            "sku": item["sku"],
            "youtube_cta": f"Activate {item['name']} ({amt}) -> {pub}/catalog",
            "social_post": f"[{item['badge']}] {item['name']} ({amt}) — {item['desc']} Live instant Stripe activation: {pub}/catalog #AI #Automation #OracleSystems",
        })
    pack = {"generated_utc": datetime.now(timezone.utc).isoformat(), "public_url": pub, "featured_top5": posts}
    with open(os.path.join(PROMO_DIR, "promo_latest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(pack, f, indent=2)
    with open(os.path.join(PROMO_DIR, "promo_latest.txt"), "w", encoding="utf-8", newline="\n") as f:
        for p in posts:
            f.write(f"#{p['rank']} [{p['wave']}] {p['social_post']}\n\n")
    return {"featured_count": len(posts), "promo_file": "deliverables/promo_packs/promo_latest.txt"}


def run_cycle() -> dict:
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8-sig"))
    heal = self_heal_services()
    cloud_gw = check_render_cloud_gateway()
    ranked = run_bandit_learning_pass(catalog)
    outreach = run_pitch_and_followup_pass(catalog, ranked)
    promo = generate_self_promo_pack(catalog, ranked)

    summary = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "total_streams_active": len(catalog.get("streams", [])),
        "waves": catalog.get("waves"),
        "services": heal,
        "cloud_gateway": cloud_gw,
        "bandit_top_5": ranked[:5],
        "outreach": outreach,
        "self_promo": promo,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2)
    with sqlite3.connect(LEARNING_DB) as con:
        con.execute("INSERT INTO engine_cycles (ts_utc, summary_json) VALUES (?, ?)", (summary["ts_utc"], json.dumps(summary)))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=int, default=300)
    args = parser.parse_args()

    if args.once:
        res = run_cycle()
        print(json.dumps(res, indent=2))
        sys.exit(0)

    if not acquire_pid_lock():
        print("[INFO] Autonomous Revenue Engine already running. Exiting duplicate instance.")
        sys.exit(0)

    print(f"[+] SovereignCore 100-Stream Autonomous Engine started (PID {os.getpid()}, interval {args.interval}s)")
    while True:
        try:
            res = run_cycle()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Streams={res['total_streams_active']} | Services={res['services']} | Drafts={res['outreach']['drafts_written']}")
        except Exception as ex:
            print(f"[ERR] Cycle exception: {ex}")
        time.sleep(max(60, args.interval))