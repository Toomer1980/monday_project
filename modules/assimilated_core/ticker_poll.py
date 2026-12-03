import ccxt
import time

def poll_market(symbol='BTC/USDT'):
    exchange = ccxt.binanceus({'enableRateLimit': True})
    print(f"[*] Polling REST feed for {symbol}...")
    
    while True:
        try:
            ticker = exchange.fetch_ticker(symbol)
            print(f"[+] Price Update | Symbol: {symbol} | Last: ${ticker.get('last')}")
        except Exception as e:
            print(f"[!] Polling Error: {e}")
        time.sleep(3)

if __name__ == "__main__":
    poll_market()