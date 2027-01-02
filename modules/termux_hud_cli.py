import json
import sys
import urllib.request

URL = sys.argv[1] if len(sys.argv) > 1 else "https://sovereigncore-gateway.onrender.com/api/hud/live"


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "SovereignCore-MobileCLI/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        d = json.loads(resp.read().decode("utf-8"))

    crm = d.get("crm_pipeline") or {}
    nx = d.get("next_codex_drop") or {}
    pa = d.get("paper_arb") or {}
    qa = ((d.get("quant_spreads") or {}).get("assets")) or {}

    print("=" * 60)
    print(f" {d.get('org', 'ORACLE SYSTEMS LLC')} // MOBILE COMMAND HUD")
    print(f" Updated UTC : {d.get('ts_utc')}")
    print("=" * 60)
    print(f" Storefront  : {d.get('storefront_skus')} SKUs | Stripe {d.get('stripe_mode')} | Paid: ${d.get('stripe_paid_usd', 0):.2f} ({d.get('stripe_paid_count', 0)} orders)")
    print(f" B2B CRM     : {sum(crm.values())} Total | Contacted={crm.get('CONTACTED', 0)} | Queued={crm.get('QUEUED_B2B', 0)} | Replied={crm.get('REPLIED', 0)}")
    print(f" Next Codex  : {nx.get('sku')} on {nx.get('date')} (${nx.get('price_usd')}, Cap {nx.get('cap')}, {nx.get('auto_time')})")
    rbs = d.get("revenue_by_source") or {}
    if rbs:
        print(" Rev By Src  :", ", ".join(f"{k}=${v:.2f}" for k, v in rbs.items()))
    print(f" Paper Arb   : Net=${pa.get('net_pnl_usd', 0):.2f} | Trades={pa.get('trades_count', 0)} | Scans={pa.get('scans', 0)} | Hurdle={pa.get('pro_hurdle_bps', 25)} bps")
    yt = d.get("youtube_metrics") or {}
    bt = d.get("quant_backtest") or {}
    if yt:
        print(" YouTube     : %s views | %s likes | %s videos | %s subs" % (yt.get("tracked_views", 0), yt.get("tracked_likes", 0), yt.get("video_count", 0), yt.get("subscribers", 0)))
    if bt:
        print(" Quant Stats : AvgSpread=%s bps | BestCorridor=%s" % (bt.get("avg_spread_bps", 0), bt.get("best_corridor", "N/A")))
    print("-" * 60)
    for sym in ("BTC", "ETH", "SOL"):
        x = qa.get(sym)
        if x:
            print(
                f" {sym:3s} | Buy {x['best_buy']['exchange']:9s} ${x['best_buy']['price']:>9,.2f} -> "
                f"Sell {x['best_sell']['exchange']:9s} ${x['best_sell']['price']:>9,.2f} | {x['spread_bps']:>4.1f} bps [{x['signal']}]"
            )
    print("=" * 60)
    print(" Storefront  : https://sovereigncore-gateway.onrender.com/catalog")
    print(" Live HUD    : https://sovereigncore-gateway.onrender.com/hud")


if __name__ == "__main__":
    main()