import time
import json
import urllib.request
from datetime import datetime
import os

def track_finances(address, db_path=r'C:\Users\toome\Desktop\SovereignCore\state_matrix.db'):
    api_url = f"https://mempool.space/api/address/{address}"
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    try:
        req = urllib.request.Request(api_url, headers={'User-Agent': 'SovereignCore-Monitor'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            
            chain_stats = data.get('chain_stats', {})
            funded = chain_stats.get('funded_txo_sum', 0) / 1e8
            spent = chain_stats.get('spent_txo_sum', 0) / 1e8
            balance = funded - spent
            
            storage_row = f"[ {timestamp} ] [FINANCIAL_LEDGER] ADDRESS: {address[:6]}...{address[-4:]} | Balance: {balance:.8f} BTC\n"
            
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            with open(db_path, 'a', encoding='utf-8', buffering=1) as f:
                f.write(storage_row)
                
            print(f"[+] FINANCIAL SYNC: Balance recorded -> {balance:.8f} BTC")
    except Exception as e:
        print(f"[!] Financial sync fault: {e}")

if __name__ == "__main__":
    target_address = "1P5ZEDWTKTFGxQjZphgWPQUpe554WKDfHQ"
    while True:
        track_finances(target_address)
        time.sleep(300)
