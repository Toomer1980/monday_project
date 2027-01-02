import base64
import glob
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
ENV_FP = os.path.join(ROOT, ".env")
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
MAP_FP = os.path.join(ROOT, "config", "printify_sku_map.json")
DB_SLE = os.path.join(ROOT, "data", "stream_learning_engine.db")
DB_CRM = os.path.join(ROOT, "data", "pronode_crm.db")
PITCH_DIR = os.path.join(ROOT, "deliverables", "autonomous_pitches")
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


def get_gmail_token():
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
        td["token"] = creds.token
        with open(GM_TOK, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return creds.token


def collect_metrics(env, gm_token):
    lines = []
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines.append("ORACLE SYSTEMS // WEEKLY UNATTENDED HEALTH DIGEST")
    lines.append(f"Generated : {now_str}")
    lines.append("Window    : Jan 22 - Mar 22, 2027 Readiness & Operations")
    lines.append("=" * 64)

    # 1. Render + Stripe LIVE
    try:
        r = requests.get("https://sovereigncore-gateway.onrender.com/api/streams/status", timeout=25)
        rj = r.json()
        lines.append(f"[STOREFRONT] HTTP {r.status_code} | SKUs={rj.get('streams_count')} | Stripe={rj.get('stripe_key_mode')}")
    except Exception as ex:
        lines.append(f"[STOREFRONT] Check warning: {str(ex)[:90]}")

    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from modules.stripe_key_resolver import resolve_stripe_live_key
    sk, sk_src = resolve_stripe_live_key()
    if sk.startswith(("sk_live_", "rk_live_")):
        try:
            sr = requests.get(
                "https://api.stripe.com/v1/checkout/sessions",
                params={"limit": 50},
                auth=(sk, ""),
                timeout=20,
            )
            if sr.status_code == 200:
                sess = sr.json().get("data") or []
                paid = [s for s in sess if s.get("payment_status") == "paid"]
                gross = sum(int(s.get("amount_total") or 0) for s in paid) / 100.0
                lines.append(f"[STRIPE LIVE] PaidSessions(Last50)={len(paid)} | GrossUSD=${gross:,.2f}")
            else:
                lines.append(f"[STRIPE LIVE] API HTTP {sr.status_code}")
        except Exception as ex:
            lines.append(f"[STRIPE LIVE] Err: {str(ex)[:90]}")

    # 2. Printify Bridge
    pt, psid = env.get("PRINTIFY_API_TOKEN", ""), env.get("PRINTIFY_SHOP_ID", "")
    mapped_n = 0
    if os.path.exists(MAP_FP):
        pm = json.load(open(MAP_FP, encoding="utf-8-sig"))
        mapped_n = sum(1 for v in (pm.get("skus") or {}).values() if v.get("product_id") and v.get("variant_id"))
    if pt and psid:
        try:
            po = requests.get(
                f"https://api.printify.com/v1/shops/{psid}/orders.json",
                headers={"Authorization": "Bearer " + pt, "User-Agent": "OracleSystems/1.0"},
                timeout=20,
            )
            if po.status_code == 200:
                od = po.json().get("data", []) if isinstance(po.json(), dict) else []
                lines.append(f"[PRINTIFY]    Shop={psid} | MappedCodexSKUs={mapped_n}/6 | LiveOrders={len(od)}")
            else:
                lines.append(f"[PRINTIFY]    Shop={psid} | MappedCodexSKUs={mapped_n}/6 | OrdersHTTP={po.status_code}")
        except Exception as ex:
            lines.append(f"[PRINTIFY]    Err: {str(ex)[:90]}")

    # 3. B2B Outreach & Gmail 7-day Replies
    if os.path.exists(DB_SLE):
        with sqlite3.connect(DB_SLE) as con:
            tot = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchone()[0]
            t1 = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file LIKE 'T1_%' AND status='SENT'").fetchone()[0]
            t2 = con.execute("SELECT COUNT(*) FROM dispatched_pitches WHERE source_file LIKE 'T2_%' AND status='SENT'").fetchone()[0]
            sent_sfs = {r[0] for r in con.execute("SELECT source_file FROM dispatched_pitches WHERE status IN ('SENT','LOGGED')").fetchall()}
            t2_all = [os.path.basename(p) for p in glob.glob(os.path.join(PITCH_DIR, "T2_*.txt"))]
            rem = sum(1 for bn in t2_all if bn not in sent_sfs)
            lines.append(f"[B2B OUTREACH] SentTotal={tot} (T1={t1}, T2={t2}) | Tier2Remaining={rem}")

    if os.path.exists(DB_CRM):
        with sqlite3.connect(DB_CRM) as con:
            st = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
            lines.append(f"[B2B CRM]      Stages={st}")

    try:
        hdrs = {"Authorization": "Bearer " + gm_token}
        prof = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/profile", headers=hdrs, timeout=15).json()
        gm_addr = prof.get("emailAddress", "ttoomer1027@gmail.com")
        msgs = requests.get(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages",
            params={"q": "newer_than:7d -from:me", "maxResults": 10},
            headers=hdrs,
            timeout=15,
        ).json().get("messages") or []
        lines.append(f"[GMAIL 443]    Mailbox={gm_addr} | InboundLast7Days={len(msgs)}")
        for m in msgs[:5]:
            det = requests.get(
                f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{m['id']}",
                params={"format": "metadata", "metadataHeaders": ["From", "Subject"]},
                headers=hdrs,
                timeout=15,
            ).json()
            hm = {h["name"].lower(): h["value"] for h in (det.get("payload") or {}).get("headers", [])}
            lines.append(f"  - {hm.get('from','')[:38]} | {hm.get('subject','')[:48]}")
    except Exception as ex:
        gm_addr = "ttoomer1027@gmail.com"
        lines.append(f"[GMAIL 443]    Inbox check err: {str(ex)[:90]}")

    # 4. YouTube Primary Channel Stats
    if os.path.exists(YT_TOK):
        try:
            from googleapiclient.discovery import build
            ytd = json.load(open(YT_TOK, encoding="utf-8-sig"))
            yc = Credentials(
                token=ytd.get("token"),
                refresh_token=ytd.get("refresh_token"),
                token_uri=ytd.get("token_uri") or "https://oauth2.googleapis.com/token",
                client_id=ytd.get("client_id"),
                client_secret=ytd.get("client_secret"),
                scopes=ytd.get("scopes"),
            )
            if yc.refresh_token:
                yc.refresh(Request())
            ch = (build("youtube", "v3", credentials=yc).channels().list(part="statistics", mine=True).execute().get("items") or [{}])[0]
            st = ch.get("statistics") or {}
            lines.append(f"[YOUTUBE]      Views={st.get('viewCount','?')} | Subs={st.get('subscriberCount','?')} | Videos={st.get('videoCount','?')}")
        except Exception as ex:
            lines.append(f"[YOUTUBE]      Err: {str(ex)[:90]}")

    # 5. Off-OneDrive Backup
    bak_val = open(BAK_TS, encoding="utf-8-sig").read().strip() if os.path.exists(BAK_TS) else "MISSING"
    lines.append(f"[BACKUP]       LastSyncUTC={bak_val} (C:\\SovereignCore_Backup)")
    lines.append("=" * 64)
    lines.append("Live Storefront: https://sovereigncore-gateway.onrender.com/catalog")
    lines.append("Live Mobile HUD: https://sovereigncore-gateway.onrender.com/hud")
    return gm_addr, "\n".join(lines)


def main():
    env = load_env()
    gm_token = get_gmail_token()
    gm_addr, body = collect_metrics(env, gm_token)
    print(body)

    if "--dry-run" in sys.argv:
        print("[DRY-RUN] Email not sent.")
        return

    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = gm_addr
    msg["Cc"] = "Toomer1980@gmail.com"
    msg["Subject"] = f"[Oracle Systems] Weekly Unattended Health Digest ({datetime.now().strftime('%Y-%m-%d')})"
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={"Authorization": "Bearer " + gm_token, "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=20,
    )
    if r.status_code == 200:
        print(f"[PASS] Weekly Digest Emailed -> To={gm_addr}, Cc=Toomer1980@gmail.com (id={r.json().get('id')})")
    else:
        print(f"[FAIL] Digest Send HTTP {r.status_code}: {r.text[:180]}")


if __name__ == "__main__":
    main()
