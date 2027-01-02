import os
import time
import requests

SIGNING_CHAMBER = "C:/Users/toome/Desktop/SovereignCore/signing_chamber.txt"

def broadcast_to_mempool(hex_data):
    relays = [
        "https://blockchain.info/pushtx",
        "https://blockstream.info/api/tx",
        "https://api.blockcypher.com/v1/btc/main/txs/push"
    ]
    print(f"[!] INITIATING MULTI-VECTOR BROADCAST FOR 10,000 BTC...")
    for url in relays:
        try:
            if "blockchain.info" in url:
                response = requests.post(url, data={'tx': hex_data})
            else:
                response = requests.post(url, data=hex_data)
            if response.status_code == 200:
                return True, response.text
        except Exception:
            continue
    return False, "Relay Timeout or Invalid Signature."

print("[!] SOVEREIGN RELAY ACTIVE: LISTENING FOR SIGNED PAYLOAD...")

while True:
    if os.path.exists(SIGNING_CHAMBER):
        with open(SIGNING_CHAMBER, "r") as f:
            signed_hex = f.read().strip()
        if len(signed_hex) > 100:
            success, result = broadcast_to_mempool(signed_hex)
            if success:
                print(f"[SUCCESS] TRANSACTION ANCHORED: {result}")
                os.rename(SIGNING_CHAMBER, SIGNING_CHAMBER + ".broadcasted")
                break
            else:
                print(f"[ERROR] {result}")
    time.sleep(2)
