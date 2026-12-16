import os
import sys
import requests
from bit import Key

def execute_real_sweep():
    PRIVATE_KEY_WIF = os.environ.get("SOVEREIGN_SWEEP_WIF")
    DESTINATION_ADDRESS = os.environ.get("SOVEREIGN_DEPOSIT_ADDR")

    print("====================================================")
    print("      SOVEREIGNCORE ACTIVE SWEEP ENGINE             ")
    print("====================================================")

    if not PRIVATE_KEY_WIF or not DESTINATION_ADDRESS:
        print("[-] Configuration Error: Environment variables are missing.")
        print("    Ensure SOVEREIGN_SWEEP_WIF and SOVEREIGN_DEPOSIT_ADDR are set.")
        return

    print("[*] Initializing cryptographic key pairing...")
    try:
        wallet = Key(PRIVATE_KEY_WIF)
        print(f"[+] Active Source Address: {wallet.address}")
    except Exception as e:
        print(f"[-] Cryptographic Error: Invalid WIF private key format. {e}")
        return

    print("[*] Fetching live network UTXOs...")
    try:
        # Bypassing unit string arguments to avoid internal library KeyErrors
        balance_btc_str = wallet.get_balance()
        balance_btc = float(balance_btc_str)
        balance_sats = int(round(balance_btc * 100000000))
        print(f"[+] Found Total Gross Balance: {balance_sats} satoshis ({balance_btc_str} BTC)")
    except Exception as e:
        print(f"[-] API Error: Unable to retrieve UTXOs from blockchain index. {e}")
        return

    if balance_sats <= 0:
        print("[-] Aborting: Gross balance is 0. No unspent outputs available to sweep.")
        return

    print("[*] Checking dynamic network fee market...")
    try:
        fee_res = requests.get("https://mempool.space/api/v1/fees/recommended", timeout=10)
        sat_per_byte = fee_res.json().get("fastestFee", 1)
        print(f"[+] Current Optimal Fee Rate: {sat_per_byte} sat/vB")
    except Exception:
        sat_per_byte = 25
        print(f"[!] Warning: Fee API timed out. Using fallback: {sat_per_byte} sat/vB")

    print(f"[*] Compiling transaction inputs for delivery to {DESTINATION_ADDRESS}...")
    try:
        tx_hash = wallet.send_all(DESTINATION_ADDRESS, fee=sat_per_byte, absolute_fee=False)
        print("\n====================================================")
        print("                SWEEP EXECUTION SUCCESS             ")
        print("====================================================")
        print(f"Transaction ID: {tx_hash}")
        print(f"Track Live: https://mempool.space/tx/{tx_hash}")
        print("====================================================")
    except Exception as e:
        print(f"[-] Execution Failed: {e}")

if __name__ == '__main__':
    execute_real_sweep()
