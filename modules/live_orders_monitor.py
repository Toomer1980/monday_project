import glob
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
MAP_FP = os.path.join(ROOT, "config", "printify_sku_map.json")
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
SLE_DB = os.path.join(ROOT, "data", "stream_learning_engine.db")
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
PQ_DIR = os.path.join(ROOT, "deliverables", "printify_queue")
KA_LOG = os.path.join(ROOT, "logs", "render_keepalive.log")
BAK_TS = r"C:\SovereignCore_Backup\last_backup_utc.txt"


def load_env():
    env = {}
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main():
    env = load_env()
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    print("=" * 74)
    print(f" ORACLE SYSTEMS // LIVE ORDER, FULFILLMENT & B2B MONITOR ({now_utc})")
    print("=" * 74)

    # 1. STRIPE LIVE BALANCE & CHECKOUT SESSIONS
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from modules.stripe_key_resolver import resolve_stripe_live_key
    sk, sk_src = resolve_stripe_live_key()
    print("\n[1. STRIPE LIVE]")
    if not sk.startswith(("sk_live_", "rk_live_")):
        print("  [WARN] STRIPE_SECRET_KEY missing or not in sk_live_ mode.")
    else:
        try:
            rb = requests.get("https://api.stripe.com/v1/balance", auth=(sk, ""), timeout=20)
            if rb.status_code == 200:
                bj = rb.json()
                avail = sum(int(x.get("amount", 0)) for x in (bj.get("available") or []) if x.get("currency") == "usd") / 100.0
                pend = sum(int(x.get("amount", 0)) for x in (bj.get("pending") or []) if x.get("currency") == "usd") / 100.0
                print(f"  Balance USD   : Available=${avail:,.2f} | Pending=${pend:,.2f}")
            else:
                print(f"  Balance HTTP  : {rb.status_code}")

            rs = requests.get(
                "https://api.stripe.com/v1/checkout/sessions",
                params={"limit": 50},
                auth=(sk, ""),
                timeout=20,
            )
            if rs.status_code == 200:
                sessions = rs.json().get("data") or []
                paid = [s for s in sessions if s.get("payment_status") == "paid"]
                open_s = [s for s in sessions if s.get("status") == "open"]
                expired = [s for s in sessions if s.get("status") == "expired"]
                gross = sum(int(s.get("amount_total") or 0) for s in paid) / 100.0
                print(f"  Sessions(50)  : Paid={len(paid)} (${gross:,.2f}) | Open={len(open_s)} | Expired={len(expired)}")
                for s in sessions[:5]:
                    ts = datetime.fromtimestamp(int(s.get("created") or 0), tz=timezone.utc).strftime("%m-%d %H:%M")
                    amt = int(s.get("amount_total") or 0) / 100.0
                    em = (s.get("customer_details") or {}).get("email") or s.get("customer_email") or "n/a"
                    sku = (s.get("metadata") or {}).get("sku") or "n/a"
                    print(f"    - {ts}Z | {s.get('payment_status','?'):<6} | ${amt:7.2f} | sku={sku:<20} | {em}")
            else:
                print(f"  Sessions HTTP : {rs.status_code} {rs.text[:120]}")
        except Exception as ex:
            print(f"  Stripe Err    : {str(ex)[:140]}")

    # 2. PRINTIFY SHOP 30053223 ORDERS & SKU MAP
    pt, psid = env.get("PRINTIFY_API_TOKEN", ""), env.get("PRINTIFY_SHOP_ID", "")
    print("\n[2. PRINTIFY FULFILLMENT BRIDGE]")
    mapped_n = 0
    if os.path.exists(MAP_FP):
        pm = json.load(open(MAP_FP, encoding="utf-8-sig"))
        mapped_n = sum(1 for v in (pm.get("skus") or {}).values() if v.get("product_id") and v.get("variant_id"))
    q_files = glob.glob(os.path.join(PQ_DIR, "*.json")) if os.path.isdir(PQ_DIR) else []
    print(f"  Shop ID       : {psid} | MappedCodexSKUs={mapped_n}/6 | LocalQueueFiles={len(q_files)}")
    if pt and psid:
        hdrs = {"Authorization": "Bearer " + pt, "User-Agent": "OracleSystems/1.0"}
        try:
            ro = requests.get(f"https://api.printify.com/v1/shops/{psid}/orders.json", headers=hdrs, timeout=20)
            if ro.status_code == 200:
                raw_o = ro.json()
                orders = raw_o.get("data", []) if isinstance(raw_o, dict) else (raw_o if isinstance(raw_o, list) else [])
                by_status = {}
                for o in orders:
                    st = str(o.get("status") or "unknown")
                    by_status[st] = by_status.get(st, 0) + 1
                print(f"  Live Orders   : Total={len(orders)} | Breakdown={by_status}")
                for o in orders[:5]:
                    tot_c = int(o.get("total_price") or 0) / 100.0
                    print(f"    - {o.get('id')} | status={o.get('status')} | total=${tot_c:.2f} | created={str(o.get('created_at',''))[:16]}")
            else:
                print(f"  Orders HTTP   : {ro.status_code} {ro.text[:140]}")
        except Exception as ex:
            print(f"  Printify Err  : {str(ex)[:140]}")

    # 3. B2B CRM & GMAIL 443 REPLIES
    print("\n[3. B2B PIPELINE & GMAIL 443 INBOX]")
    if os.path.exists(SLE_DB):
        with sqlite3.connect(SLE_DB) as con:
            tot = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchone()[0]
            t1 = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file LIKE 'T1_%' AND status='SENT'").fetchone()[0]
            t2 = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file LIKE 'T2_%' AND status='SENT'").fetchone()[0]
            sent_sfs = {r[0] for r in con.execute("SELECT source_file FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchall()}
            t2_all = [os.path.basename(p) for p in glob.glob(os.path.join(PITCH_DIR, "T2_*.txt"))]
            rem = sum(1 for bn in t2_all if bn not in sent_sfs)
            print(f"  Outreach DB   : SentTotal={tot} (T1={t1}, T2={t2}) | Tier2Remaining={rem}")

    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
            print(f"  CRM Stages    : {stages}")
            hot = con.execute(
                "SELECT company, email, stage, updated_utc FROM prospects "
                "WHERE UPPER(stage) IN ('REPLIED','PROPOSAL_SENT','HOT','CLOSED_WON') "
                "ORDER BY updated_utc DESC LIMIT 5"
            ).fetchall()
            for h in hot:
                print(f"    - {h[0]:<22} | {h[1]:<28} | {h[2]:<10} | {str(h[3] or '')[:19]}")

    if os.path.exists(GM_TOK):
        try:
            td = json.load(open(GM_TOK, encoding="utf-8-sig"))
            creds = Credentials(
                token=td.get("token"),
                refresh_token=td.get("refresh_token"),
                token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                client_id=td.get("client_id"),
                client_secret=td.get("client_secret"),
                scopes=td.get("scopes"),
            )
            if creds.refresh_token:
                creds.refresh(Request())
            gh = {"Authorization": "Bearer " + creds.token}
            prof = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/profile", headers=gh, timeout=15).json()
            msgs = requests.get(
                "https://gmail.googleapis.com/gmail/v1/users/me/messages",
                params={"q": "newer_than:3d -from:me", "maxResults": 8},
                headers=gh,
                timeout=15,
            ).json().get("messages") or []
            print(f"  Gmail 443     : {prof.get('emailAddress')} | InboundLast72h={len(msgs)}")
            for m in msgs[:5]:
                det = requests.get(
                    f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{m['id']}",
                    params={"format": "metadata", "metadataHeaders": ["From", "Subject"]},
                    headers=gh,
                    timeout=15,
                ).json()
                hm = {h["name"].lower(): h["value"] for h in (det.get("payload") or {}).get("headers", [])}
                print(f"    - From: {hm.get('from','')[:36]:<36} | {hm.get('subject','')[:42]}")
        except Exception as ex:
            print(f"  Gmail Err     : {str(ex)[:140]}")

    # 4. INFRASTRUCTURE HEARTBEAT
    print("\n[4. INFRASTRUCTURE HEARTBEAT]")
    last_ka = "(no keep-alive log yet)"
    if os.path.exists(KA_LOG):
        ka_lines = [ln.strip() for ln in open(KA_LOG, encoding="utf-8", errors="replace") if ln.strip()]
        if ka_lines:
            last_ka = ka_lines[-1]
    bak_val = open(BAK_TS, encoding="utf-8-sig").read().strip() if os.path.exists(BAK_TS) else "MISSING"
    print(f"  Render Ping   : {last_ka}")
    print(f"  Backup Sync   : {bak_val} (C:\\SovereignCore_Backup)")
    print("=" * 74)


if __name__ == "__main__":
    main()
