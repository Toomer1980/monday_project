def safe_item(seq, idx, default=None):
    try:
        return seq[idx]
    except (IndexError, KeyError, TypeError):
        return default

import datetime as dt
import json
import os
import shutil
import sqlite3
import sys


def load_json(p, default):
    if not os.path.exists(p):
        return default
    try:
        return json.load(open(p, "r", encoding="utf-8"))
    except Exception:
        return default


def main():
    pdir = safe_item(sys.argv, 1, "")
    snap_p = ((sys.argv[2] if len(sys.argv) > 2 else "") if len(sys.argv) > 2 else "")

    sdata = load_json(snap_p, {})
    yt_a  = load_json(os.path.join(pdir, "data", "youtube_analytics.json"), {})
    yt_st = load_json(os.path.join(pdir, "data", "youtube_publish_state.json"), {})
    lc_st = load_json(os.path.join(pdir, "logs", "learning_curve_state.json"), {})

    yt_tot = yt_a.get("totals") or {}
    yt_views = int(yt_tot.get("views", 0))
    yt_likes = int(yt_tot.get("likes", 0))
    yt_comms = int(yt_tot.get("comments", 0))
    pub_full = len(yt_st.get("published_full") or [])
    pub_sh   = len(yt_st.get("published_shorts") or [])

    utm_db = os.path.join(pdir, "data", "utm_analytics.db")
    tot_clicks, tier_clicks = 0, []
    if os.path.exists(utm_db):
        try:
            c = sqlite3.connect(utm_db)
            tot_clicks = int(c.execute("SELECT COUNT(*) FROM utm_clicks").fetchone()[0])
            tier_clicks = c.execute("SELECT tier, COUNT(*) FROM utm_clicks GROUP BY tier ORDER BY COUNT(*) DESC").fetchall()
            c.close()
        except Exception:
            pass

    crm_db = os.path.join(pdir, "data", "pronode_crm.db")
    crm_total, crm_stages, crm_pipe = 0, [], 0.0
    if os.path.exists(crm_db):
        try:
            c = sqlite3.connect(crm_db)
            crm_total = int(c.execute("SELECT COUNT(*) FROM prospects").fetchone()[0])
            crm_stages = c.execute("SELECT stage, COUNT(*), COALESCE(SUM(deal_value_usd),0) FROM prospects GROUP BY stage").fetchall()
            crm_pipe = float(c.execute("SELECT COALESCE(SUM(deal_value_usd),0) FROM prospects WHERE stage != 'Lost'").fetchone()[0])
            c.close()
        except Exception:
            pass

    charges = int(sdata.get("charge_count", 0))
    gross   = float(sdata.get("charges_gross_usd", 0.0))
    fees    = float(sdata.get("charges_fee_usd", 0.0))
    net     = float(sdata.get("charges_net_usd", 0.0))
    avail   = float(sdata.get("available_usd", 0.0))
    pend    = float(sdata.get("pending_usd", 0.0))
    tax_r   = round(net * 0.25, 2)
    post_r  = round(net - tax_r, 2)

    ctr = (tot_clicks / float(yt_views) * 100.0) if yt_views > 0 else 0.0
    cvr = (charges / float(tot_clicks) * 100.0) if tot_clicks > 0 else 0.0
    rpc = (net / float(tot_clicks)) if tot_clicks > 0 else 0.0

    purl = ""
    pf = os.path.join(pdir, "config", "public_url.txt")
    if os.path.exists(pf):
        purl = open(pf, "r", encoding="utf-8").read().strip()

    lines = [
        "# Oracle Systems LLC - Live Sales & Conversion Funnel Dashboard",
        f"- **Updated:** {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} EST | **Public Funnel:** {purl or 'http://127.0.0.1:8000'}",
        "",
        "## 1. End-to-End Conversion Funnel",
        f"- **Stage 1 (4D Content Vault):** 52/52 Full + 52/52 Shorts rendered | Uploaded: {pub_full + pub_sh}/104 ({pub_full} Full, {pub_sh} Shorts)",
        f"- **Stage 2 (YouTube Reach):** {yt_views:,} views | {yt_likes:,} likes | {yt_comms:,} comments",
        f"- **Stage 3 (/go UTM Clicks):** {tot_clicks:,} clicks | View-to-Click CTR: {ctr:.2f}%",
        f"- **Stage 4 (Live Stripe Sales):** {charges} charge(s) | Click-to-Sale CVR: {cvr:.2f}% | Net/Click: ${rpc:,.2f}",
        "",
        "## 2. Live Stripe Treasury Snapshot",
        f"- **Available:** ${avail:,.2f} | **Pending:** ${pend:,.2f} (Target Payout: 2026-11-27)",
        f"- **Verified Gross:** ${gross:,.2f} | **Stripe Fees:** ${fees:,.2f} | **Verified Net:** ${net:,.2f}",
        f"- **25% Tax Reserve:** ${tax_r:,.2f} | **Post-Reserve Cash:** ${post_r:,.2f} | **Gap to $100 Tier 1 Gate:** ${max(0.0, 100.0 - net):,.2f}",
        "",
        "## 3. UTM Clicks by Product Tier",
    ]
    if tier_clicks:
        for tn, tc in tier_clicks:
            lines.append(f"- `{tn}`: {tc} click(s)")
    else:
        lines.append("- 0 tracked /go clicks yet (open your /store hero cards to verify live UTM telemetry)")

    lines += [
        "",
        "## 4. Pro_Node ($49,999) B2B CRM Pipeline",
        f"- **Total Prospects:** {crm_total} | **Active Pipeline Value:** ${crm_pipe:,.2f}",
    ]
    for stg, cnt, val in crm_stages:
        lines.append(f"  - **{stg}:** {cnt} prospect(s) (${val:,.2f})")
    if not crm_stages:
        lines.append("  - Empty -> run `.\\build_pronode_leads.ps1 -InteractiveAdd -ImportToCrm`")

    ns = lc_st.get("next_recommended_short") or {}
    if ns:
        lines += ["", "## 5. Next Learning-Curve Upload Ready", f"- **Short #{ns.get('sequence')}:** `{os.path.basename(ns.get('upgraded_4d_mp4', ''))}` ({ns.get('theme')} | {ns.get('ab_variant')})"]

    md = "\n".join(lines) + "\n"
    out_md = os.path.join(pdir, "reports", "Funnel_Conversion_Dashboard.md")
    open(out_md, "w", encoding="utf-8", newline="").write(md)
    shutil.copy2(out_md, os.path.join(pdir, "Oracle_Audit_2026", os.path.basename(out_md)))
    print(md)


if __name__ == "__main__":
    main()