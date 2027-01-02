import json
import os
import sqlite3
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDERS_DB = os.path.join(ROOT, "data", "stream_orders.db")
LEARNING_DB = os.path.join(ROOT, "data", "stream_learning_engine.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
YT_JSON = os.path.join(ROOT, "data", "youtube_analytics.json")


def safe_get_json(url, timeout=4):
    try:
        r = requests.get(url, timeout=timeout)
        return r.json() if r.status_code == 200 else {"error": f"HTTP {r.status_code}"}
    except Exception as ex:
        return {"error": str(ex)[:90]}


def main():
    print("============================================================")
    print(" ORACLE SYSTEMS LLC // 100-STREAM EXECUTIVE COMMAND BRIEF")
    print(f" UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("============================================================")

    # 1. Local + Cloud Gateways
    loc = safe_get_json("http://127.0.0.1:8010/api/streams/status", timeout=3)
    cld = safe_get_json("https://sovereigncore-gateway.onrender.com/api/streams/status", timeout=12)
    holo = safe_get_json("http://127.0.0.1:8008/api/entity/status", timeout=3)

    print(f" Local Hub (8010)   : v{loc.get('version','?')} | Streams={loc.get('streams_count','?')} | Stripe={loc.get('stripe_key_mode','ERR')}")
    print(f" Cloud Render (24/7): v{cld.get('version','?')} | Streams={cld.get('streams_count','?')} | Stripe={cld.get('stripe_key_mode','OFFLINE')}")
    print(f" M.O.N.D.A.Y. (8008): v{holo.get('version','?')} | Model={holo.get('active_model','?')} | Memory={holo.get('memory_messages','?')} msgs")

    # 2. Verified Orders & Revenue
    orders_cnt, rev_usd = 0, 0.0
    if os.path.exists(ORDERS_DB):
        with sqlite3.connect(ORDERS_DB) as con:
            orders_cnt, cents = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_cents),0) FROM orders WHERE payment_status='paid'").fetchone()
            rev_usd = round(cents / 100.0, 2)
    print(f"\n Verified 100-Stream Orders : {orders_cnt} | Net Revenue: ${rev_usd:,.2f}")

    # 3. Bandit Learning Leaders & Outreach Funnel
    if os.path.exists(LEARNING_DB):
        with sqlite3.connect(LEARNING_DB) as con:
            con.row_factory = sqlite3.Row
            top5 = con.execute("SELECT sku, wave, clicks, pitches_sent, checkouts_started, paid_orders, last_score FROM stream_bandit ORDER BY last_score DESC LIMIT 5").fetchall()
            out_stats = con.execute("SELECT status, COUNT(*) AS c FROM outreach_log GROUP BY status").fetchall()
            cycles = con.execute("SELECT COUNT(*) FROM engine_cycles").fetchone()[0]
        print(f" Autonomous Cycles Logged   : {cycles}")
        print(" Outreach Pipeline          : " + (", ".join(f"{r['status']}={r['c']}" for r in out_stats) if out_stats else "No touches yet"))
        print("\n Top 5 Thompson-Bandit Streams:")
        for i, r in enumerate(top5, 1):
            print(f"   {i}. [{r['wave']}] {r['sku']:28s} | score={r['last_score']:.3f} | pitches={r['pitches_sent']} | checkouts={r['checkouts_started']} | paid={r['paid_orders']}")

    # 4. Warm CRM Replies & YouTube Feeder
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            replied = con.execute("SELECT company, email FROM prospects WHERE UPPER(stage)='REPLIED'").fetchall()
        print(f"\n Warm Replied CRM Prospects : {len(replied)}")
        for co, em in replied[:5]:
            print(f"   - {co} ({em})")

    if os.path.exists(YT_JSON):
        try:
            yt = json.load(open(YT_JSON, encoding="utf-8-sig")).get("totals") or {}
            print(f"\n YouTube Feeder Telemetry   : {yt.get('videos',0)} videos | {yt.get('views',0)} views | {yt.get('likes',0)} likes")
        except Exception:
            pass
    print("============================================================")


if __name__ == "__main__":
    main()