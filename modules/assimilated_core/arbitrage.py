import ccxt
import time
import sys

def init_exchanges():
    return {
        'kraken': ccxt.kraken({'enableRateLimit': True}),
        'binanceus': ccxt.binanceus({'enableRateLimit': True})
    }

def scan_arbitrage_with_fees(symbol='BTC/USD', min_net_spread=0.1):
    exchanges = init_exchanges()
    # Estimated standard retail taker fees (adjust to match your exact account tier)
    fees = {'kraken': 0.0026, 'binanceus': 0.0020}
    
    print(f"[*] Initialized fee-aware scanner for {symbol} (Min Net Spread: {min_net_spread}%)...")

    while True:
        try:
            prices = {}
            for name, ex in exchanges.items():
                ticker = ex.fetch_ticker(symbol)
                prices[name] = ticker['ask']

            low_ex = min(prices, key=prices.get)
            high_ex = max(prices, key=prices.get)

            if low_ex == high_ex:
                time.sleep(2)
                continue

            low_price = prices[low_ex]
            high_price = prices[high_ex]
            
            gross_spread = ((high_price - low_price) / low_price) * 100
            net_spread = gross_spread - (fees[low_ex] * 100 + fees[high_ex] * 100)

            if net_spread >= min_net_spread:
                print(f"\n[+] NET PROFIT LOCKED: Net {net_spread:.4f}% (Gross: {gross_spread:.4f}%) | Buy {low_ex} @ {low_price} -> Sell {high_ex} @ {high_price}")
            else:
                print(f"[-] Gross: {gross_spread:.4f}% | Net: {net_spread:.4f}% (Below threshold)", end='\r')

            time.sleep(3)
        except Exception as e:
            print(f"\n[!] Execution fault: {e}")
            time.sleep(5)

if __name__ == "__main__":
    threshold = 0.1 if len(sys.argv) < 2 else float(sys.argv[1])
    scan_arbitrage_with_fees(symbol='BTC/USD', min_net_spread=threshold)