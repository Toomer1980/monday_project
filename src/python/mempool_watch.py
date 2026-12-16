import requests
import json
import time

def monitor_mempool():
    auth = ("sovereign_admin", "sovereign_pass")
    while True:
        try:
            r = requests.post("http://127.0.0.1:8332", 
                             auth=auth, 
                             json={"method": "getrawmempool", "params": [True]})
            data = r.json()['result']
            for txid, info in data.items():
                if info['fee'] > 0.001: # Watching for high-priority movers
                    print(f"[!] HIGH-PRIORITY TX DETECTED: {txid[:10]}...")
            time.sleep(60)
        except:
            print("[!] NODE SYNC PENDING...")
            time.sleep(10)

if __name__ == "__main__":
    monitor_mempool()
