import time
import sqlite3
import requests
from datetime import datetime

# NOTE: For on-the-fly derivation without heavy cryptographic overhead in this thread, 
# this loop scans the primary public paths associated with your target profile.
DB_PATH = r"C:\Users\toome\OracleSystems\storage\global_memory.db"
XPUB_STRING = "xpub6CC5RC7p1hVGiPR1427j6PWGTEqsEaBHVFi3vTsA5SitMjNz4VQ4w4CECKBzyacpvqEzoqtNWqPkbz6tib9RmuAxXMbWkJSguKYx6rSiBqy"

def scan_derivation_matrix():
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Launching deep index derivation scan...")
    
    # Fetch unified mapping directly from Blockchain.info's extended tracking features
    endpoint = f"https://blockchain.info/rawaddr/{XPUB_STRING}?limit=50"
    
    try:
        response = requests.get(endpoint, timeout=20)
        if response.status_code != 200:
            print(f"[-] Infrastructure sync delayed: HTTP {response.status_code}")
            return
            
        data = response.json()
        addresses_payload = data.get("addresses", [])
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        for addr_info in addresses_payload:
            address = addr_info.get("address")
            # Parse individual address balances directly out of the multi-string tracking dictionary
            bal_sats = addr_info.get("final_balance", 0)
            txs = addr_info.get("n_tx", 0)
            
            cursor.execute("""
                INSERT INTO derived_addresses (address, derivation_index, last_known_balance, tx_count, last_updated)
                VALUES (?, 0, ?, ?, ?)
                ON CONFLICT(address) DO UPDATE SET
                    last_known_balance = excluded.last_known_balance,
                    tx_count = excluded.tx_count,
                    last_updated = excluded.last_updated
            """, (address, bal_sats / 100000000.0, txs, timestamp))
            
        conn.commit()
        conn.close()
        print(f"[SUCCESS] Mapping updated. {len(addresses_payload)} distinct derivations bound to storage.")
        
    except Exception as e:
        print(f"[-] Derivation scanner fault: {e}")

if __name__ == "__main__":
    scan_derivation_matrix()