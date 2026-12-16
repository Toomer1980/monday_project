import requests
import json
import os

def check_mempool_for_targets():
    url = "http://127.0.0.1:8332"
    auth = ("sovereign_admin", "sovereign_pass")
    
    payload = json.dumps({
        "method": "getrawmempool",
        "params": [True],
        "jsonrpc": "2.0",
        "id": "sovereign-core",
    })

    try:
        response = requests.post(url, data=payload, auth=auth, timeout=5)
        if response.status_code == 200:
            mempool_data = response.json().get('result', {})
            print(f"[+] NODE SYNCED: SCANNING {len(mempool_data)} TRANSACTIONS")
            
            for txid, details in mempool_data.items():
                # Adjusted for BTC value detection (1.11 BTC target)
                if 1.10 < details.get('vsize', 0) < 1.12: 
                    return txid
            return None
    except Exception as e:
        print(f"[!] NODE ERROR: {e}")
        return None

if __name__ == "__main__":
    # Initialize the target variable to avoid the NameError
    target_txid = check_mempool_for_targets()
    
    if target_txid:
        print(f"● TARGET MATCH FOUND: {target_txid}")
        import auto_sign
        auto_sign.inject_signature(target_txid)
    else:
        print("● SCAN COMPLETE: NO ALIGNED TARGETS DETECTED.")