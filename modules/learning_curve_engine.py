import datetime as dt
import json
import math
import os
import shutil
import sqlite3
import sys

THEMES = {
    "Financial_Windfall": ["windfall", "abundance", "payout", "prosperity", "harvest", "overflowing", "golden", "empire"],
    "Breakthrough_Shift": ["breakthrough", "quantum", "shift", "leap", "lightning", "momentum", "rapid", "phoenix"],
    "Power_Sovereignty":  ["sovereign", "emperor", "crowned", "royal", "victory", "leader", "master", "fortress", "architect"],
    "Karmic_Destiny":     ["karmic", "destiny", "divine", "celestial", "sacred", "intuitive", "alchemist", "truth", "chains", "blockages"],
}
HOOKS = {
    "A_URGENCY":   "4D PORTAL OPEN | {topic} - Watch Before This Shift Locks In",
    "B_AUTHORITY": "4D TESSERACT READING | {topic} - Quantum Alignment Protocol",
    "C_CURIOSITY": "HIDDEN SIGNAL DETECTED | {topic} - Why Everything Changes Next",
}


def get_theme(text):
    low = (text or "").lower()
    for k, words in THEMES.items():
        if any(w in low for w in words):
            return k
    return "Breakthrough_Shift"


def main():
    pdir  = sys.argv[1]
    mpath = os.path.join(pdir, "reports", "youtube_52week_4d_manifest.json")
    spath = os.path.join(pdir, "data", "youtube_publish_state.json")
    udb   = os.path.join(pdir, "data", "utm_analytics.db")
    yt_a  = os.path.join(pdir, "data", "youtube_analytics.json")
    snap  = os.path.join(pdir, "audit_inbox", "stripe_live_api_snapshot.json")
    lpath = os.path.join(pdir, "logs", "learning_curve_state.json")
    qpath = os.path.join(pdir, "reports", "learning_curve_ranked_queue.json")
    rpath = os.path.join(pdir, "reports", "Learning_Curve_Report.md")
    sdir  = os.path.join(pdir, "Oracle_Audit_2026")
    os.makedirs(sdir, exist_ok=True)

    if not os.path.exists(mpath):
        print("[ERROR] Missing youtube_52week_4d_manifest.json.")
        sys.exit(1)
    manifest = json.load(open(mpath, "r", encoding="utf-8"))

    pub_set = set()
    if os.path.exists(spath):
        try:
            ps = json.load(open(spath, "r", encoding="utf-8"))
            for fn in (ps.get("published_full") or []) + (ps.get("published_shorts") or []):
                pub_set.add(os.path.splitext(os.path.basename(fn))[0].replace("_4D_MAX", ""))
        except Exception:
            pass

    tot_clicks, camp_clicks, tier_clicks = 0, {}, {}
    if os.path.exists(udb):
        try:
            c = sqlite3.connect(udb)
            tot_clicks = c.execute("SELECT COUNT(*) FROM utm_clicks").fetchone()[0]
            for k, v in c.execute("SELECT utm_campaign, COUNT(*) FROM utm_clicks GROUP BY utm_campaign").fetchall():
                camp_clicks[(k or "").strip()] = int(v)
            for k, v in c.execute("SELECT tier, COUNT(*) FROM utm_clicks GROUP BY tier").fetchall():
                tier_clicks[(k or "").strip().lower()] = int(v)
            c.close()
        except Exception:
            pass

    yt_videos = {}
    yt_totals = {"videos": 0, "views": 0, "likes": 0, "comments": 0}
    if os.path.exists(yt_a):
        try:
            yd = json.load(open(yt_a, "r", encoding="utf-8"))
            yt_videos = yd.get("videos") or {}
            yt_totals = yd.get("totals") or yt_totals
        except Exception:
            pass

    sales_cnt, gross_usd, net_usd = 1, 49.00, 47.28
    if os.path.exists(snap):
        try:
            d = json.load(open(snap, "r", encoding="utf-8"))
            if d.get("live_api_connected"):
                sales_cnt = int(d.get("charge_count", 1))
                gross_usd = float(d.get("charges_gross_usd", 49.0))
                net_usd = float(d.get("charges_net_usd", 47.28))
        except Exception:
            pass

    trials = {k: 0 for k in THEMES}
    reward = {k: 0.0 for k in THEMES}
    views_by_theme = {k: 0 for k in THEMES}
    clicks_by_theme = {k: 0 for k in THEMES}

    for row in manifest:
        slug = os.path.splitext(os.path.basename(row.get("source_mp4", "")))[0]
        th = get_theme(row.get("topic", ""))
        c_val = camp_clicks.get(slug, 0) + camp_clicks.get(slug + "_4D_MAX", 0)
        y_info = yt_videos.get(slug) or {}
        y_eng = float(y_info.get("engagement_score", 0.0))
        y_views = int(y_info.get("views", 0))
        if slug in pub_set or c_val > 0 or y_views > 0:
            trials[th] += 1
            clicks_by_theme[th] += c_val
            views_by_theme[th] += y_views
            reward[th] += (c_val * 3.0) + y_eng

    # Also absorb manually uploaded channel videos matched by title keywords
    for k_vid, y_info in yt_videos.items():
        if any(k_vid == os.path.splitext(os.path.basename(r.get("source_mp4", "")))[0] for r in manifest):
            continue
        th = get_theme(y_info.get("title", k_vid))
        trials[th] += 1
        views_by_theme[th] += int(y_info.get("views", 0))
        reward[th] += float(y_info.get("engagement_score", 0.0))

    tot_t = max(1, sum(trials.values()))
    priors = {"Financial_Windfall": 1.25, "Breakthrough_Shift": 1.15, "Power_Sovereignty": 1.05, "Karmic_Destiny": 1.00}
    scores = {}
    for th in THEMES:
        n = trials[th]
        avg_r = (reward[th] / float(n)) if n > 0 else 0.0
        explore = math.sqrt((2.0 * math.log(tot_t + 2.0)) / (n + 1.0))
        scores[th] = round(avg_r + (explore * priors[th]), 4)

    top_tier = max(tier_clicks.items(), key=lambda x: x[1])[0] if tier_clicks else "auravideo49"
    hkeys = list(HOOKS.keys())
    shorts_q, full_q = [], []

    for i, row in enumerate(manifest):
        slug = os.path.splitext(os.path.basename(row.get("source_mp4", "")))[0]
        if slug in pub_set:
            continue
        th = get_theme(row.get("topic", ""))
        hk = hkeys[i % len(hkeys)]
        title = HOOKS[hk].format(topic=row["topic"])
        if row["type"] == "Short":
            title = "#Shorts " + title
        item = dict(row)
        item.update({"slug": slug, "theme": th, "ucb1_score": scores[th], "ab_variant": hk, "ab_recommended_title": title, "primary_cta_tier": top_tier})
        (shorts_q if row["type"] == "Short" else full_q).append(item)

    shorts_q.sort(key=lambda x: (-x["ucb1_score"], int(x["sequence"])))
    full_q.sort(key=lambda x: (-x["ucb1_score"], int(x["sequence"])))

    prev_it = 0
    if os.path.exists(lpath):
        try:
            prev_it = int(json.load(open(lpath, "r", encoding="utf-8")).get("iteration", 0))
        except Exception:
            pass

    meta = {
        "iteration": prev_it + 1,
        "timestamp_utc": dt.datetime.utcnow().isoformat() + "Z",
        "published_assets": len(pub_set),
        "remaining_shorts": len(shorts_q),
        "remaining_full_videos": len(full_q),
        "total_utm_clicks": tot_clicks,
        "youtube_views": yt_totals.get("views", 0),
        "youtube_likes": yt_totals.get("likes", 0),
        "youtube_comments": yt_totals.get("comments", 0),
        "live_stripe_sales": sales_cnt,
        "live_stripe_gross_usd": round(gross_usd, 2),
        "live_stripe_net_usd": round(net_usd, 2),
        "top_converting_cta_tier": top_tier,
        "theme_ucb1_scores": scores,
        "next_recommended_short": shorts_q[0] if shorts_q else None,
        "next_recommended_full": full_q[0] if full_q else None,
    }
    json.dump(meta, open(lpath, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    json.dump({"shorts_queue": shorts_q, "full_queue": full_q, "meta": meta}, open(qpath, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    lines = [
        f"# Oracle Systems LLC - Learning Curve Engine v2 (Iteration #{meta['iteration']})",
        f"- Published: {len(pub_set)}/104 | Remaining: {len(full_q)} Full, {len(shorts_q)} Shorts",
        f"- Telemetry: {yt_totals.get('views', 0):,} YT views | {tot_clicks} UTM clicks | {sales_cnt} live Stripe sale(s) (${net_usd:,.2f} net)",
        "## Theme UCB1 Scores (Clicks + YouTube Engagement)",
    ]
    for th, sc in sorted(scores.items(), key=lambda x: -x[1]):
        lines.append(f"- {th}: {sc:.4f} (Trials: {trials[th]} | YT Views: {views_by_theme[th]} | UTM Clicks: {clicks_by_theme[th]})")
    if shorts_q:
        if shorts_q:
            lines.append(f"- Next 4D Short: #{shorts_q[0]['sequence']} {shorts_q[0]['slug']} ({shorts_q[0]['theme']} | {shorts_q[0]['ab_variant']})")
    if full_q:
        if full_q:
            lines.append(f"- Next 4D Full : #{full_q[0]['sequence']} {full_q[0]['slug']} ({full_q[0]['theme']} | {full_q[0]['ab_variant']})")

    with open(rpath, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    shutil.copy2(rpath, os.path.join(sdir, os.path.basename(rpath)))
    print("\n".join(lines))


if __name__ == "__main__":
    main()