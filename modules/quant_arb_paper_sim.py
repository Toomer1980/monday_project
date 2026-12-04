import json
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.quant_spread_monitor import scan_spreads  # noqa: E402

LEDGER_FP = os.path.join(ROOT, "data", "quant_paper_ledger.json")
NOTIONAL_USD = 1000.0
PRO_HURDLE_PCT = 0.25      # 10 bps buy + 10 bps sell + 5 bps slippage = 25 bps
RETAIL_HURDLE_PCT = 0.50   # Standard retail taker benchmark = 50 bps
COOLDOWN_MIN = 15


def run_paper_sim():
    rep = scan_spreads()
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    if os.path.exists(LEDGER_FP):
        try:
            ledger = json.load(open(LEDGER_FP, encoding="utf-8-sig"))
        except Exception:
            ledger = {}
    else:
        ledger = {}

    ledger.setdefault("notional_usd", NOTIONAL_USD)
    ledger.setdefault("pro_hurdle_bps", int(round(PRO_HURDLE_PCT * 100)))
    ledger.setdefault("retail_hurdle_bps", int(round(RETAIL_HURDLE_PCT * 100)))
    ledger.setdefault("scans", 0)
    ledger.setdefault("trades_count", 0)
    ledger.setdefault("gross_pnl_usd", 0.0)
    ledger.setdefault("fees_slippage_usd", 0.0)
    ledger.setdefault("net_pnl_usd", 0.0)
    ledger.setdefault("retail_net_pnl_usd", 0.0)
    ledger.setdefault("last_asset_trade_utc", {})
    ledger.setdefault("trades", [])

    ledger["scans"] += 1
    new_trades = []
    for sym, info in (rep.get("assets") or {}).items():
        sp_pct = float(info.get("spread_pct") or 0.0)
        if sp_pct <= PRO_HURDLE_PCT:
            continue
        last_ts = ledger["last_asset_trade_utc"].get(sym)
        if last_ts:
            try:
                if now - datetime.fromisoformat(last_ts) < timedelta(minutes=COOLDOWN_MIN):
                    continue
            except Exception:
                pass

        gross_usd = round(NOTIONAL_USD * (sp_pct / 100.0), 2)
        pro_cost = round(NOTIONAL_USD * (PRO_HURDLE_PCT / 100.0), 2)
        ret_cost = round(NOTIONAL_USD * (RETAIL_HURDLE_PCT / 100.0), 2)
        net_pro = round(gross_usd - pro_cost, 2)
        net_ret = round(gross_usd - ret_cost, 2)

        tr = {
            "ts_utc": now_iso,
            "asset": sym,
            "buy_ex": info["best_buy"]["exchange"],
            "buy_price": info["best_buy"]["price"],
            "sell_ex": info["best_sell"]["exchange"],
            "sell_price": info["best_sell"]["price"],
            "spread_bps": info["spread_bps"],
            "gross_usd": gross_usd,
            "pro_fee_slip_usd": pro_cost,
            "net_pnl_usd": net_pro,
            "retail_net_usd": net_ret,
        }
        ledger["trades"].append(tr)
        ledger["trades"] = ledger["trades"][-100:]
        ledger["trades_count"] += 1
        ledger["gross_pnl_usd"] = round(ledger["gross_pnl_usd"] + gross_usd, 2)
        ledger["fees_slippage_usd"] = round(ledger["fees_slippage_usd"] + pro_cost, 2)
        ledger["net_pnl_usd"] = round(ledger["net_pnl_usd"] + net_pro, 2)
        ledger["retail_net_pnl_usd"] = round(ledger["retail_net_pnl_usd"] + net_ret, 2)
        ledger["last_asset_trade_utc"][sym] = now_iso
        new_trades.append(tr)

    ledger["updated_utc"] = now_iso
    os.makedirs(os.path.dirname(LEDGER_FP), exist_ok=True)
    json.dump(ledger, open(LEDGER_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    summary = {
        "ts_utc": now_iso,
        "scans": ledger["scans"],
        "trades_count": ledger["trades_count"],
        "new_trades_this_scan": len(new_trades),
        "gross_pnl_usd": ledger["gross_pnl_usd"],
        "fees_slippage_usd": ledger["fees_slippage_usd"],
        "net_pnl_usd": ledger["net_pnl_usd"],
        "retail_net_pnl_usd": ledger["retail_net_pnl_usd"],
        "pro_hurdle_bps": ledger["pro_hurdle_bps"],
        "last_trade": ledger["trades"][-1] if ledger["trades"] else None,
    }
    return summary


if __name__ == "__main__":
    print(json.dumps(run_paper_sim(), indent=2))