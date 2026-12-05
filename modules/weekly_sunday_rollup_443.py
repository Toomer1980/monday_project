import base64
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
BAK_DIR = os.path.join(ROOT, "backups", "state_snapshots")
MEM_DB = os.path.join(ROOT, "data", "monday_entity_memory.db")
OWNER_EMAIL = "Toomer1980@gmail.com"
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"


def get_latest_backup():
    if not os.path.isdir(BAK_DIR):
        return "None"
    zips = sorted([f for f in os.listdir(BAK_DIR) if f.endswith(".zip")])
    if not zips:
        return "None"
    latest = zips[-1]
    kb = round(os.path.getsize(os.path.join(BAK_DIR, latest)) / 1024.0, 1)
    return f"{latest} ({kb} KB, {len(zips)} snapshots kept)"


def build_rollup():
    hud = {}
    for url in ("http://127.0.0.1:8010/api/hud/live", RENDER_BASE + "/api/hud/live"):
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200:
                hud = r.json()
                break
        except Exception:
            pass

    crm = hud.get("crm_pipeline") or {}
    yt = hud.get("youtube_metrics") or {}
    pa = hud.get("paper_arb") or {}
    bt = hud.get("quant_backtest") or {}
    rbs = hud.get("revenue_by_source") or {}
    buckets = yt.get("buckets") or {}
    tiers = bt.get("fee_tier_sensitivity") or {}
    top_v = yt.get("top_video") or {}

    today = datetime.now().strftime("%Y-%m-%d")
    subj = f"[Oracle Systems WEEKLY ROLLUP] {today} | Stripe ${hud.get('stripe_paid_usd', 0):.2f} | YT {yt.get('tracked_views', 0)} views | CRM {sum(crm.values())}"

    src_lines = [f"  - {k}: ${v:,.2f}" for k, v in rbs.items()] or ["  - No live paid orders recorded in current window"]
    tier_lines = [
        f"  - {k.replace('_', ' '):>6s}: Net ${v.get('net_pnl_usd', 0):>6.2f} (WinRate {v.get('win_rate_pct', 0)}%)"
        for k, v in tiers.items()
    ] or ["  - No paper trades evaluated yet"]

    body = "\n".join([
        f"ORACLE SYSTEMS LLC // WEEKLY EXECUTIVE ROLLUP ({today})",
        "=" * 62,
        f"1. REVENUE & STOREFRONT ({hud.get('storefront_skus', 116)} SKUs | Stripe {hud.get('stripe_mode', 'LIVE')})",
        f"   Recent Paid Total : ${hud.get('stripe_paid_usd', 0):,.2f} USD ({hud.get('stripe_paid_count', 0)} orders)",
        "   Attributed By Channel (?src=):",
        *src_lines,
        "",
        "2. B2B AGENCY PIPELINE",
        f"   Total Tracked : {sum(crm.values())} | Contacted={crm.get('CONTACTED', 0)} | Queued={crm.get('QUEUED_B2B', 0)} | Replied={crm.get('REPLIED', 0)}",
        f"   Outbound Runway : ~{round(crm.get('QUEUED_B2B', 0) / 5.0, 1)} days at 5 studios/day (auto-replenish armed)",
        "",
        "3. YOUTUBE CHANNEL PERFORMANCE (UCa-c8zShp_fB8o36nG2zolA)",
        f"   Reach : {yt.get('tracked_views', 0)} views | {yt.get('tracked_likes', 0)} likes | {yt.get('video_count', 0)} videos | {yt.get('subscribers', 0)} subs",
        f"   Top Video : {top_v.get('title', 'N/A')} ({top_v.get('views', 0)} views)",
        f"   Buckets   : Codex={buckets.get('codex_drops', {}).get('views', 0)}v | 4D Vault={buckets.get('vault_4d', {}).get('views', 0)}v | Tarot={buckets.get('tarot_shorts', {}).get('views', 0)}v",
        "",
        "4. QUANT MULTI-EXCHANGE PAPER ARB BACKTEST ($1k/Leg)",
        f"   Scans={pa.get('scans', 0)} | Trades={pa.get('trades_count', 0)} | AvgSpread={bt.get('avg_spread_bps', 0)} bps | Best={bt.get('best_corridor', 'N/A')}",
        *tier_lines,
        "",
        "5. SYSTEM RESILIENCE & BACKUPS",
        f"   Latest State Backup : {get_latest_backup()}",
        f"   Live 24/7 Cloud HUD : {RENDER_BASE}/hud",
        f"   Live Storefront     : {RENDER_BASE}/catalog",
    ])
    return subj, body


def main():
    send_live = "--send" in sys.argv
    subj, body = build_rollup()
    if not send_live:
        print("[WEEKLY ROLLUP DRY-RUN]", subj)
        print(body)
        return

    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = OWNER_EMAIL
    msg["Subject"] = subj
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=20,
    )
    print(f"[WEEKLY ROLLUP SENT] HTTP {r.status_code} | id={r.json().get('id') if r.status_code == 200 else r.text[:120]}")


if __name__ == "__main__":
    main()