import requests
import json
import time

# Connection to the Oxford Sanctum Node
URL = "http://127.0.0.1:8332"
AUTH = ("sovereign_admin", "sovereign_pass")

def get_mempool_stream():
    payload = json.dumps({"method": "getrawmempool", "params": [True], "jsonrpc": "2.0", "id": "mempool"})
    try:
        response = requests.post(URL, data=payload, auth=AUTH)
        return response.json()['result']
    except:
        return None

def display_titan_hud():
    print("\033[94m--- SOVEREIGN TITAN HUD: MEMPOOL SCANNER ---\033[0m")
    mempool = get_mempool_stream()
    
    if mempool:
        # Sort by highest fee/value to see the "Whales"
        for txid in list(mempool.keys())[:10]:
            size = mempool[txid]['vsize']
            fee = mempool[txid]['fees']['base']
            print(f" > [SCANNING] TXID: {txid[:16]}... | SIZE: {size}vB | FEE: {fee} BTC")
    else:
        print("\033[91m [!] SIGHT BLINDED: NODE OFFLINE\033[0m")

if __name__ == "__main__":
    while True:
        display_titan_hud()
        time.sleep(5)