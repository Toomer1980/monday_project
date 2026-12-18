import json
import os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER_FP = os.path.join(ROOT, "data", "quant_paper_ledger.json")
OUT_JSON = os.path.join(ROOT, "reports", "quant_backtest_summary.json")


def main():
    ledger = json.load(open(LEDGER_FP, encoding="utf-8-sig")) if os.path.exists(LEDGER_FP) else {}
    trades = ledger.get("trades") or []
    notional = float(ledger.get("notional_usd") or 1000.0)

    tiers = {}
    for bps in (10, 25, 35, 50):
        cost_usd = notional * (bps / 10000.0)
        net_total = 0.0
        wins = 0
        for t in trades:
            net = float(t.get("gross_usd") or 0.0) - cost_usd
            net_total += net
            if net > 0:
                wins += 1
        tiers[f"{bps}_bps"] = {
            "net_pnl_usd": round(net_total, 2),
            "win_rate_pct": round((wins / len(trades)) * 100.0, 1) if trades else 0.0,
            "profitable_trades": wins,
        }

    by_asset, by_corridor = {}, {}
    for t in trades:
        a = t.get("asset", "UNK")
        c = f"{t.get('buy_ex', '?')}->{t.get('sell_ex', '?')}"
        by_asset[a] = by_asset.get(a, 0) + 1
        by_corridor[c] = by_corridor.get(c, 0) + 1

    best_corridor = max(by_corridor.items(), key=lambda kv: kv[1])[0] if by_corridor else "N/A"
    avg_bps = round(sum(float(t.get("spread_bps") or 0.0) for t in trades) / len(trades), 1) if trades else 0.0

    summary = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "scans": int(ledger.get("scans") or 0),
        "trades_analyzed": len(trades),
        "avg_spread_bps": avg_bps,
        "best_corridor": best_corridor,
        "by_asset": by_asset,
        "by_corridor": by_corridor,
        "fee_tier_sensitivity": tiers,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(summary, open(OUT_JSON, "w", encoding="utf-8", newline="\n"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()