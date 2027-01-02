import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from modules.sovereign_env import (
    env_bool,
    get_public_domain,
    get_stripe_secret_key,
    load_sovereign_env,
)

LEDGER_PATH = os.path.join(BASE_DIR, "data", "live_business_ledger.json")
ACTION_QUEUE_PATH = os.path.join(BASE_DIR, "data", "monday_action_queue.json")
BRIEF_PATH = os.path.join(BASE_DIR, "reports", "monday_live_ops_brief.md")
CRM_DB = os.path.join(BASE_DIR, "data", "pronode_crm.db")
MEM_DB = os.path.join(BASE_DIR, "data", "monday_entity_memory.db")


def check_local_services():
    targets = {
        "ollama_11434": "http://127.0.0.1:11434/api/tags",
        "sovereign_daemon_8000": "http://127.0.0.1:8000/api/health",
        "monday_holo_8008": "http://127.0.0.1:8008/api/entity/status",
        "revenue_hub_8010": "http://127.0.0.1:8010/api/streams/status",
    }
    out = {}
    for k, url in targets.items():
        try:
            r = requests.get(url, timeout=2.5)
            out[k] = "ONLINE" if r.status_code == 200 else f"HTTP_{r.status_code}"
        except Exception:
            out[k] = "OFFLINE"
    return out


def fetch_real_stripe_ledger():
    sk, mode, src = get_stripe_secret_key()
    res = {
        "mode": mode,
        "source": src,
        "available_usd": None,
        "pending_usd": None,
        "recent_paid_sessions_count": 0,
        "recent_paid_gross_usd": 0.0,
        "error": None,
    }
    if not sk:
        res["error"] = "STRIPE_SECRET_KEY not configured in .env"
        return res
    try:
        import stripe
        stripe.api_key = sk
        try:
            bal = stripe.Balance.retrieve().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict()
            avail = sum(x.get("amount", 0) for x in bal.get("available", []) if x.get("currency") == "usd")
            pend = sum(x.get("amount", 0) for x in bal.get("pending", []) if x.get("currency") == "usd")
            res["available_usd"] = round(avail / 100.0, 2)
            res["pending_usd"] = round(pend / 100.0, 2)
        except Exception as bex:
            res["balance_note"] = str(bex)[:160]

        sessions = stripe.checkout.Session.list(limit=25).to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict().to_dict()
        paid = [s for s in sessions.get("data", []) if s.get("payment_status") == "paid"]
        res["recent_paid_sessions_count"] = len(paid)
        res["recent_paid_gross_usd"] = round(sum((s.get("amount_total") or 0) for s in paid) / 100.0, 2)
    except Exception as ex:
        res["error"] = str(ex)[:220]
    return res


def scan_real_crm():
    if not os.path.exists(CRM_DB):
        return {"total_real": 0, "replied": [], "contacted_count": 0}
    with sqlite3.connect(CRM_DB) as con:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute("SELECT * FROM prospects WHERE stage != 'ARCHIVED_SANDBOX'").fetchall()]
    replied = [
        {"id": r["id"], "company": r["company"], "email": r["email"], "deal_value": r.get("deal_value") or r.get("deal_value_usd"), "notes": (r.get("notes") or "")[:180]}
        for r in rows
        if (r.get("stage") or "").upper() == "REPLIED"
    ]
    contacted = sum(1 for r in rows if (r.get("stage") or "").upper() == "CONTACTED")
    return {"total_real": len(rows), "contacted_count": contacted, "replied": replied}


def check_env_readiness():
    env = load_sovereign_env(override=False)
    _, mode, _ = get_stripe_secret_key()
    pub = get_public_domain()
    return {
        "stripe_live": mode == "LIVE",
        "simulation_disabled": not env_bool("SIMULATION_MODE", False),
        "public_domain_permanent": (not pub.startswith("http://127.0.0.1")) and ("trycloudflare.com" not in pub),
        "public_domain_current": pub,
        "smtp_configured": bool(env.get("SMTP_USER", "").strip() and env.get("SMTP_PASS", "").strip()),
    }


def generate_local_monday_brief(ledger: dict) -> str:
    ollama_url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    prompt = (
        "You are M.O.N.D.A.Y., Thomas Toomer's sovereign local operations partner for Oracle Systems LLC. "
        "Write a crisp 5-bullet executive operations brief using ONLY the exact verified JSON below. "
        "Do not invent metrics, do not claim you changed external settings, and highlight the top 1-2 revenue actions.\n\n"
        + json.dumps(ledger, indent=2)
    )
    try:
        r = requests.post(
            f"{ollama_url}/api/generate",
            json={"model": "monday-core:latest", "prompt": prompt, "stream": False, "options": {"num_predict": 220, "temperature": 0.3}},
            timeout=45,
        )
        if r.status_code == 200:
            txt = (r.json().get("response") or "").strip()
            if txt:
                return txt
    except Exception:
        pass
    return "Local Ollama brief skipped (model busy or offline); structured ledger updated cleanly."


def run_cycle():
    load_sovereign_env(override=True)
    now_utc = datetime.now(timezone.utc).isoformat()
    services = check_local_services()
    stripe_live = fetch_real_stripe_ledger()
    crm = scan_real_crm()
    readiness = check_env_readiness()

    ledger = {
        "ts_utc": now_utc,
        "org": os.environ.get("ORG_NAME", "Oracle Systems LLC"),
        "env_mode": os.environ.get("SOVEREIGN_ENV", "production"),
        "simulation_mode": env_bool("SIMULATION_MODE", False),
        "services": services,
        "stripe_live_ledger": stripe_live,
        "crm_real_pipeline": crm,
        "production_readiness": readiness,
    }
    os.makedirs(os.path.dirname(LEDGER_PATH), exist_ok=True)
    with open(LEDGER_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ledger, f, indent=2)

    actions = []
    for p in crm["replied"]:
        actions.append({
            "priority": "P0_REVENUE",
            "action": f"Send closing reply to {p['company']} ({p['email']}) for ${p['deal_value']} Creator Stack / Build",
            "draft": "deliverables/b2b_drafts/REPLY_Motionvillee_Closing.txt",
        })
    if not readiness["public_domain_permanent"]:
        actions.append({
            "priority": "P1_INFRA",
            "action": "Set permanent HTTPS PUBLIC_DOMAIN in .env (replace temporary trycloudflare.com URL)",
        })
    if not readiness["smtp_configured"]:
        actions.append({
            "priority": "P1_OUTREACH",
            "action": "Add Gmail App Password to SMTP_PASS in .env to enable automated B2B dispatch & receipts",
        })

    with open(ACTION_QUEUE_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"ts_utc": now_utc, "actions": actions}, f, indent=2)

    brief_txt = generate_local_monday_brief(ledger)
    os.makedirs(os.path.dirname(BRIEF_PATH), exist_ok=True)
    with open(BRIEF_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# M.O.N.D.A.Y. Live Production Ops Brief\nGenerated: {now_utc}\n\n{brief_txt}\n\n## Verified Ledger\n```json\n{json.dumps(ledger, indent=2)}\n```\n")

    # Audit to M.O.N.D.A.Y. SQLite memory
    if os.path.exists(MEM_DB):
        try:
            with sqlite3.connect(MEM_DB) as con:
                con.execute(
                    "CREATE TABLE IF NOT EXISTS tool_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts_utc TEXT NOT NULL, tool_name TEXT NOT NULL, summary TEXT NOT NULL)"
                )
                con.execute(
                    "INSERT INTO tool_audit (ts_utc, tool_name, summary) VALUES (?, ?, ?)",
                    (now_utc, "monday_sovereign_ops", json.dumps({"stripe_mode": stripe_live["mode"], "paid_recent": stripe_live["recent_paid_sessions_count"], "real_replied": len(crm["replied"])})),
                )
        except Exception:
            pass

    return ledger


if __name__ == "__main__":
    res = run_cycle()
    print(json.dumps(res, indent=2))