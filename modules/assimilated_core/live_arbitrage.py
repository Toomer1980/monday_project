import ccxt
import time
import sys
import os
from dotenv import load_dotenv

# Automatically load variables from local .env file into environment scope
load_dotenv()

def init_live_exchanges():
    return {
        'kraken': ccxt.kraken({
            'apiKey': os.getenv('KRAKEN_API_KEY'),
            'secret': os.getenv('KRAKEN_SECRET'),
            'enableRateLimit': True
        }),
        'binanceus': ccxt.binanceus({
            'apiKey': os.getenv('BINANCEUS_API_KEY'),
            'secret': os.getenv('BINANCEUS_SECRET'),
            'enableRateLimit': True
        })
    }

def execute_live_arbitrage(symbol='BTC/USD', order_amount=0.001, min_net_spread=0.3):
    exchanges = init_live_exchanges()
    fees = {'kraken': 0.0026, 'binanceus': 0.0020}
    
    print(f"[*] LIVE TRADING ACTIVE: Target {symbol} | Size: {order_amount} | Min Net Spread: {min_net_spread}%")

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
                print(f"\n[+] NET SPREAD TARGET MET: {net_spread:.4f}% (Gross: {gross_spread:.4f}%)")
                print(f"[*] Executing BUY on {low_ex} for {order_amount} {symbol} @ ~{low_price}")
                
                buy_order = exchanges[low_ex].create_market_buy_order(symbol, order_amount)
                print(f"[+] Buy Order ID: {buy_order.get('id')}")

                print(f"[*] Executing SELL on {high_ex} for {order_amount} {symbol} @ ~{high_price}")
                sell_order = exchanges[high_ex].create_market_sell_order(symbol, order_amount)
                print(f"[+] Sell Order ID: {sell_order.get('id')}")
                
                print("[*] Trade cycle executed. Pausing for reconciliation.")
                time.sleep(15)
            else:
                print(f"[-] Gross: {gross_spread:.4f}% | Net: {net_spread:.4f}% (Below threshold)", end='\r')

            time.sleep(2)
        except Exception as e:
            print(f"\n[!] Critical execution fault: {e}")
            time.sleep(5)

if __name__ == "__main__":
    threshold = 0.3 if len(sys.argv) < 2 else float(sys.argv[1])
    execute_live_arbitrage(symbol='BTC/USD', order_amount=0.001, min_net_spread=threshold)