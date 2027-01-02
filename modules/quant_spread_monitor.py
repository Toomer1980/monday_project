import concurrent.futures
import json
import os
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_JSON = os.path.join(ROOT, "reports", "quant_spread_live.json")
ALERT_PCT = 0.35


def fetch_kraken():
    out = {}
    try:
        r = requests.get("https://api.kraken.com/0/public/Ticker?pair=XBTUSD,ETHUSD,SOLUSD", timeout=6).json().get("result") or {}
        for k, v in r.items():
            sym = "BTC" if "XBT" in k else ("ETH" if "ETH" in k else ("SOL" if "SOL" in k else None))
            if sym:
                out[sym] = round(float(v["c"][0]), 2)
    except Exception:
        pass
    return "Kraken", out


def fetch_coinbase():
    out = {}
    for sym in ("BTC", "ETH", "SOL"):
        try:
            r = requests.get(f"https://api.coinbase.com/v2/prices/{sym}-USD/spot", timeout=5).json()
            amt = ((r.get("data") or {}).get("amount"))
            if amt:
                out[sym] = round(float(amt), 2)
        except Exception:
            pass
    return "Coinbase", out


def fetch_binance_us():
    out = {}
    try:
        r = requests.get("https://api.binance.us/api/v3/ticker/price", timeout=6).json()
        want = {"BTCUSD": "BTC", "ETHUSD": "ETH", "SOLUSD": "SOL", "BTCUSDT": "BTC", "ETHUSDT": "ETH", "SOLUSDT": "SOL"}
        if isinstance(r, list):
            for row in r:
                s = want.get(row.get("symbol"))
                if s and s not in out:
                    out[s] = round(float(row["price"]), 2)
    except Exception:
        pass
    return "BinanceUS", out


def scan_spreads():
    exchanges = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for name, prices in pool.map(lambda fn: fn(), (fetch_kraken, fetch_coinbase, fetch_binance_us)):
            if prices:
                exchanges[name] = prices

    assets = {}
    alerts = []
    for sym in ("BTC", "ETH", "SOL"):
        quotes = {ex: p[sym] for ex, p in exchanges.items() if sym in p and p[sym] > 0}
        if not quotes:
            continue
        low_ex = min(quotes, key=quotes.get)
        high_ex = max(quotes, key=quotes.get)
        low_p, high_p = quotes[low_ex], quotes[high_ex]
        spread_pct = round(((high_p - low_p) / low_p) * 100.0, 4) if low_p > 0 else 0.0
        entry = {
            "quotes": quotes,
            "best_buy": {"exchange": low_ex, "price": low_p},
            "best_sell": {"exchange": high_ex, "price": high_p},
            "spread_pct": spread_pct,
            "spread_bps": round(spread_pct * 100.0, 1),
            "signal": "ARB_WATCH" if spread_pct >= ALERT_PCT else "NORMAL",
        }
        assets[sym] = entry
        if spread_pct >= ALERT_PCT:
            alerts.append(f"{sym}: Buy {low_ex} (${low_p:,.2f}) -> Sell {high_ex} (${high_p:,.2f}) | +{spread_pct:.2f}%")

    report = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "exchanges_online": sorted(exchanges.keys()),
        "threshold_pct": ALERT_PCT,
        "assets": assets,
        "alerts": alerts,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(report, open(OUT_JSON, "w", encoding="utf-8", newline="\n"), indent=2)
    return report


if __name__ == "__main__":
    rep = scan_spreads()
    print(json.dumps(rep, indent=2))