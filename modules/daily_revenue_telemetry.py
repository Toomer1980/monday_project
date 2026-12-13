import json
import os
import sqlite3
import time
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
ULTRA_FP = os.path.join(ROOT, "data", "ultra_4k60_state.json")
ROLLOUT_FP = os.path.join(ROOT, "data", "yt_master_4k_rollout_state.json")
HUD_FP = os.path.join(ROOT, "config", "hud_summary_public.json")
DIGEST_FP = os.path.join(ROOT, "reports", "daily_revenue_digest.json")

os.makedirs(os.path.dirname(DIGEST_FP), exist_ok=True)


def load_env(keys, default=""):
    if isinstance(keys, str):
        keys = (keys,)
    for k in keys:
        v = os.environ.get(k, "").strip()
        if v:
            return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                ek, ev = ln.split("=", 1)
                if ek.strip() in keys and ev.strip():
                    return ev.strip().strip('"').strip("'")
    return default


def load_json(fp, default):
    if os.path.exists(fp):
        try:
            return json.load(open(fp, encoding="utf-8-sig"))
        except Exception:
            pass
    return default


def fetch_stripe():
    sk = load_env(("STRIPE_SECRET_KEY", "STRIPE_API_KEY", "STRIPE_LIVE_SECRET_KEY"))
    out = {"live_key": False, "available_usd": 0.0, "pending_usd": 0.0, "paid_24h_usd": 0.0, "paid_30d_usd": 0.0, "paid_orders_30d": 0}
    if not sk:
        return out
    out["live_key"] = sk.startswith("sk_live_")
    auth = (sk, "")
    try:
        br = requests.get("https://api.stripe.com/v1/balance", auth=auth, timeout=15)
        if br.status_code == 200:
            bj = br.json()
            out["available_usd"] = round(sum(x.get("amount", 0) for x in (bj.get("available") or []) if x.get("currency") == "usd") / 100.0, 2)
            out["pending_usd"] = round(sum(x.get("amount", 0) for x in (bj.get("pending") or []) if x.get("currency") == "usd") / 100.0, 2)
    except Exception:
        pass
    try:
        now_ts = int(time.time())
        t24 = now_ts - 86400
        t30 = now_ts - 30 * 86400
        cr = requests.get("https://api.stripe.com/v1/charges", auth=auth, params={"limit": 50, "created[gte]": t30}, timeout=15)
        if cr.status_code == 200:
            for ch in (cr.json().get("data") or []):
                if ch.get("paid") and not ch.get("refunded") and ch.get("status") == "succeeded":
                    amt = (ch.get("amount") or 0) / 100.0
                    out["paid_30d_usd"] = round(out["paid_30d_usd"] + amt, 2)
                    out["paid_orders_30d"] += 1
                    if int(ch.get("created") or 0) >= t24:
                        out["paid_24h_usd"] = round(out["paid_24h_usd"] + amt, 2)
    except Exception:
        pass
    return out


def fetch_printify():
    ptok = load_env("PRINTIFY_API_TOKEN")
    pshop = load_env("PRINTIFY_SHOP_ID", "30053223")
    out = {"shop_id": pshop, "orders_total": 0, "orders_recent": []}
    if not ptok or not pshop.isdigit():
        return out
    try:
        r = requests.get(
            f"https://api.printify.com/v1/shops/{pshop}/orders.json",
            params={"limit": 10},
            headers={"Authorization": f"Bearer {ptok}", "User-Agent": "OracleSystems-Telemetry/1.0"},
            timeout=15,
        )
        if r.status_code == 200:
            j = r.json()
            data = j.get("data") if isinstance(j, dict) else (j if isinstance(j, list) else [])
            out["orders_total"] = int(j.get("total", len(data))) if isinstance(j, dict) else len(data)
            out["orders_recent"] = [
                {"id": o.get("id"), "status": o.get("status"), "total_price": o.get("total_price")}
                for o in (data or [])[:5]
            ]
    except Exception:
        pass
    return out


def main():
    stripe_m = fetch_stripe()
    printify_m = fetch_printify()
    ultra_d = load_json(ULTRA_FP, {"done": {}})
    rollout_d = load_json(ROLLOUT_FP, {"live_clean_4k": {}})

    crm_stages = {}
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            crm_stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    digest = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "stripe": stripe_m,
        "printify": printify_m,
        "b2b_crm": crm_stages,
        "ultra_4k60_done": len(ultra_d.get("done") or {}),
        "youtube_clean_4k_live": len(rollout_d.get("live_clean_4k") or {}),
    }
    with open(DIGEST_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(digest, f, indent=2)

    if os.path.exists(HUD_FP):
        hud = load_json(HUD_FP, {})
        hud["updated_utc"] = digest["ts_utc"]
        hud["stripe_available_usd"] = stripe_m["available_usd"]
        hud["stripe_pending_usd"] = stripe_m["pending_usd"]
        hud["stripe_paid_30d_usd"] = stripe_m["paid_30d_usd"]
        hud["printify_orders"] = printify_m["orders_total"]
        hud["ultra_4k60_done"] = f"{digest['ultra_4k60_done']}/24"
        hud["youtube_clean_4k_live"] = f"{digest['youtube_clean_4k_live']}/24"
        hud["b2b_queued"] = int(crm_stages.get("QUEUED_B2B", 0))
        hud["b2b_contacted"] = int(crm_stages.get("CONTACTED", 0))
        with open(HUD_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(hud, f, indent=2)

    print("=" * 78)
    print(" ORACLE SYSTEMS LLC // LIVE REVENUE & PIPELINE COMMAND DIGEST")
    print("=" * 78)
    print(f"  [STRIPE LIVE] Available=${stripe_m['available_usd']:,.2f} | Pending=${stripe_m['pending_usd']:,.2f} | 24h=${stripe_m['paid_24h_usd']:,.2f} | 30d=${stripe_m['paid_30d_usd']:,.2f} ({stripe_m['paid_orders_30d']} orders)")
    print(f"  [PRINTIFY]    Shop={printify_m['shop_id']} | Orders={printify_m['orders_total']}")
    print(f"  [4K MEDIA]    4K60_Bloom={digest['ultra_4k60_done']}/24 | YouTube_Clean4K_Live={digest['youtube_clean_4k_live']}/24")
    print(f"  [B2B CRM]     {crm_stages}")
    print(f"  [SAVED]       {DIGEST_FP}")
    print("=" * 78)


if __name__ == "__main__":
    main()
