import os
import sys
import requests
from bit import Key

def discover_vault():
    print("====================================================")
    print("       SOVEREIGN-CORE: DISCOVERY MODE ACTIVE        ")
    print("====================================================")
    key_data = ""
    path = "artifact.txt"
    if os.path.exists(path):
        print("[*] Reading key data from artifact.txt...")
        with open(path, "r") as f:
            key_data = f.read().strip()
    else:
        print("[!] artifact.txt not found. Checking system environment variables...")
        key_data = os.environ.get("SOVEREIGN_SWEEP_WIF", "")
    if not key_data:
        print("[-] Error: No private key found in artifact.txt or SOVEREIGN_SWEEP_WIF.")
        return
    if ":" in key_data:
        key_data = key_data.split(":")[-1]
    print("[*] Parsing cryptographic key substrate...")
    try:
        wallet = Key(key_data)
        derived_address = wallet.address
        print("-" * 64)
        print(f" [!] PUBLIC ADDRESS DERIVED: {derived_address}")
        print("-" * 64)
    except Exception as e:
        print(f"[-] Cryptographic Error: Invalid key formatting. {e}")
        return
    print("[*] Querying public blockchain database for active UTXOs...")
    try:
        balance_btc = wallet.get_balance()
        print(f"[+] Verified Live On-Chain Balance: {balance_btc} BTC")
        if float(balance_btc) > 0:
            print("\n[SUCCESS] Active vault funds found. Run ignite.py to execute sweep.")
        else:
            print("\n[*] Discovery complete. Address is clear with 0 active network UTXOs.")
    except Exception as e:
        print(f"[-] API Network Error: Could not verify ledger state. {e}")

if __name__ == '__main__':
    discover_vault()
