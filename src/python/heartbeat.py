import requests
import json
import time
import os

def check_pulse():
    url = "http://127.0.0.1:8332"
    # These credentials MUST match what you put in bitcoin.conf
    auth = ("sovereign_admin", "sovereign_pass")
    payload = json.dumps({"method": "getblockchaininfo", "params": [], "jsonrpc": "2.0", "id": "hb"})

    try:
        response = requests.post(url, data=payload, auth=auth, timeout=2)
        if response.status_code == 200:
            data = response.json()['result']
            blocks = data['blocks']
            headers = data['headers']
            # Checks if we are fully synced with the network
            status = "● [ONLINE] ALIGNED" if blocks == headers else "● [SYNCING] CATCHING UP"
            return f"{status} | BLOCKS: {blocks}"
    except Exception:
        return "○ [OFFLINE] CONNECTION REFUSED - CHECK BITCOIN.CONF"

if __name__ == "__main__":
    print("--- SOVEREIGN CORE: NODE MONITOR ---")
    while True:
        print(f"[{time.strftime('%H:%M:%S')}] {check_pulse()}")
        time.sleep(10)