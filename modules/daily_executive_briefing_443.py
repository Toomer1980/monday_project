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
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
HUD_FP = os.path.join(ROOT, "reports", "executive_hud_live.json")
OWNER_EMAIL = "Toomer1980@gmail.com"
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"


def build_briefing():
    hud = {}
    try:
        r = requests.get("http://127.0.0.1:8010/api/hud/live", timeout=10)
        if r.status_code == 200:
            hud = r.json()
    except Exception:
        pass
    if not hud and os.path.exists(HUD_FP):
        hud = json.load(open(HUD_FP, encoding="utf-8-sig"))

    render_ok = False
    try:
        render_ok = requests.get(RENDER_BASE + "/api/health", timeout=20).status_code == 200
    except Exception:
        pass

    crm = hud.get("crm_pipeline") or {}
    if not crm and os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            crm = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    nx = hud.get("next_codex_drop") or {}
    yt = hud.get("youtube_metrics") or {}
    q_assets = ((hud.get("quant_spreads") or {}).get("assets")) or {}
    spread_lines = []
    for sym in ("BTC", "ETH", "SOL"):
        x = q_assets.get(sym)
        if x:
            spread_lines.append(
                f"  - {sym}: Buy {x['best_buy']['exchange']} (${x['best_buy']['price']:,.2f}) -> "
                f"Sell {x['best_sell']['exchange']} (${x['best_sell']['price']:,.2f}) | {x['spread_pct']}% ({x['signal']})"
            )

    today = datetime.now().strftime("%Y-%m-%d")
    subj = f"[Oracle Systems HUD] Daily Briefing {today} | Stripe ${hud.get('stripe_paid_usd', 0):,.2f} | CRM {sum(crm.values())}"
    body = "\n".join([
        f"ORACLE SYSTEMS LLC // AUTONOMOUS DAILY BRIEFING ({today})",
        "=" * 58,
        f"Render 24/7 Gateway : {'ONLINE (HTTP 200)' if render_ok else 'CHECK RENDER'} -> {RENDER_BASE}/hud",
        f"Live Storefront     : {hud.get('storefront_skus', 116)} SKUs | Stripe {hud.get('stripe_mode', 'LIVE')}",
        f"Recent Paid Revenue : ${hud.get('stripe_paid_usd', 0):,.2f} USD ({hud.get('stripe_paid_count', 0)} orders)",
        f"B2B CRM Pipeline    : Contacted={crm.get('CONTACTED', 0)} | Queued={crm.get('QUEUED_B2B', 0)} | Replied={crm.get('REPLIED', 0)}",
        f"Next Codex Drop     : {nx.get('sku', 'CDX-002')} on {nx.get('date', '2026-12-05')} (${nx.get('price_usd', 29)}, Cap {nx.get('cap', 233)})",
        "YouTube Reach       : %s views | %s likes (%s videos, %s subs)" % (yt.get("tracked_views", 0), yt.get("tracked_likes", 0), yt.get("video_count", 0), yt.get("subscribers", 0)),
        "",
        "Multi-Exchange Quant Spreads (Kraken / Coinbase / Binance.US):",
        *(spread_lines or ["  - No live exchange quotes cached"]),
        "",
        "Command Links:",
        f"  Live HUD        : {RENDER_BASE}/hud",
        f"  Live Storefront : {RENDER_BASE}/catalog",
    ])
    return subj, body


def main():
    send_live = "--send" in sys.argv
    subj, body = build_briefing()
    if not send_live:
        print("[BRIEFING DRY-RUN] Subject:", subj)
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
    print(f"[BRIEFING SENT] HTTP {r.status_code} | id={r.json().get('id') if r.status_code == 200 else r.text[:120]}")


if __name__ == "__main__":
    main()