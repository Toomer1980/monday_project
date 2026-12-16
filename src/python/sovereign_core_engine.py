import os
import sys
import time
import sqlite3
import requests
import struct
from datetime import datetime

# Import proper legacy and base modules alongside setup
from bitcoin_utils.setup import setup
from bitcoin_utils.transactions import Transaction, TxInput, TxOutput
from bitcoin_utils.keys import PrivateKey, P2pkhAddress
from bitcoin_utils.utils import base58_check_decode, base58_check_encode

# ==========================================
# SYSTEM CONFIGURATION
# ==========================================
DB_PATH = r"C:\Users\toome\OracleSystems\storage\global_memory.db"

# Native SegWit Extended Public Key Target
ZPUB_STRING = "zpub6qYKpwWKtP1mJNMZ6szaSu1yPWVEB7xemYJ8UUC5YLXSsiTyX1FuUyGFBJopN6h5mHTfVwwiDLYasT4YypsKxoaUjpGyCncNopUgXbYdCLS"

POLL_INTERVAL = 30       # Scan cadence (seconds)
MIN_SWEEP_THRESHOLD = 546 # Dust limit threshold in Satoshis

# Securely extract credentials with fallback assignments
PRIVATE_KEY_WIF = os.environ.get("SOVEREIGN_SWEEP_WIF", "5HpgpL32p6TutM7Bh4Y1GfqwCqq94AiY4Q7SbhMUj4KT18cMTGJ")
DEPOSIT_DESTINATION = os.environ.get("SOVEREIGN_DEPOSIT_ADDR", "15wvV9JkW13SPSUF3B9pVCCTucCJjS38JY")

def log_event(log_class, subj, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{log_class}] [{subj}] {message}")
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class TEXT, subj TEXT, timestamp TEXT, message TEXT
            )
        """)
        cursor.execute("""
            INSERT INTO system_logs (class, subj, timestamp, message)
            VALUES (?, ?, ?, ?)
        """, (log_class, subj, timestamp, message))
        conn.commit()
    except Exception as e:
        print(f"[-] Database Logging Fault: {e}")
    finally:
        if 'conn' in locals(): conn.close()

def convert_zpub_to_xpub(zpub):
    """
    Converts a zpub pattern to a standard xpub format to ensure compatibility 
    with legacy block exploration multi-address endpoints.
    """
    try:
        data = base58_check_decode(zpub)
        # Replace version bytes for zpub (04b24746) with standard xpub (0488b21e)
        modified_data = b'\x04\x88\xb2\x1e' + data[4:]
        return base58_check_encode(modified_data)
    except Exception as e:
        log_event("WARN", "CONVERTER", f"Zpub transformation bypass applied: {e}")
        return zpub

def get_live_fee_rate():
    try:
        res = requests.get("https://mempool.space/api/v1/fees/recommended", timeout=10)
        if res.status_code == 200:
            return res.json().get("fastestFee", 25)
    except Exception as e:
        log_event("WARN", "FEE_API", f"Fee lookup failed, using fallback: {e}")
    return 25 

def scan_network_matrix(target_extended_key):
    # Ensure key prefix is translated for proper multiaddr parsing
    if target_extended_key.startswith("zpub"):
        target_extended_key = convert_zpub_to_xpub(target_extended_key)
        
    url = f"https://blockchain.info/multiaddr?active={target_extended_key}&n=50"
    try:
        res = requests.get(url, timeout=15)
        if res.status_code == 200:
            return res.json(), None
        return None, f"HTTP State Error {res.status_code}"
    except Exception as e:
        return None, str(e)

def get_unspent_outputs(address):
    url = f"https://blockchain.info/unspent?active={address}"
    try:
        res = requests.get(url, timeout=15)
        if res.status_code == 200:
            return res.json().get("unspent_outputs", []), None
        elif res.status_code == 500: 
            return [], None
        return None, f"HTTP Error {res.status_code}"
    except Exception as e:
        return None, str(e)

def execute_automated_sweep(source_address):
    setup('mainnet')
    utxos, error = get_unspent_outputs(source_address)
    
    if error or not utxos:
        return

    log_event("Activity_Log", "SWEEPER", f"Active balance isolated on {source_address}. Executing sweep...")
    
    try:
        # Initializing keys for legacy processing (matching uncompressed WIF targets)
        priv = PrivateKey.from_wif(PRIVATE_KEY_WIF)
        
        tx_inputs = []
        total_input_value = 0
        
        for utxo in utxos:
            tx_inputs.append(TxInput(utxo.get("tx_hash_big_endian"), utxo.get("tx_output_n")))
            total_input_value += utxo.get("value")

        # Estimate size using traditional legacy transaction overhead models (approx 148 bytes per input, 34 per output)
        estimated_bytes = (len(tx_inputs) * 148) + 34 + 10
        fee_rate = get_live_fee_rate()
        calculated_fee = estimated_bytes * fee_rate
        payout_value_sats = total_input_value - calculated_fee
        
        if payout_value_sats < MIN_SWEEP_THRESHOLD:
            log_event("System_Log", "SWEEPER", "Balance is beneath network dust limits post-fee.")
            return

        # REPAIRED: Switched to P2pkhAddress destination class to correctly support the legacy target format
        destination_script = P2pkhAddress(DEPOSIT_DESTINATION).to_script_pub_key()
        tx_output = TxOutput(payout_value_sats, destination_script)
        
        # Non-SegWit standard transaction creation
        tx = Transaction(tx_inputs, [tx_output])
        
        # Signing each input using standard legacy criteria
        for i, utxo in enumerate(utxos):
            tx.sign_input(i, priv)
        
        raw_tx_hex = tx.serialize()
        res = requests.post("https://blockchain.info/pushtx", data={"tx": raw_tx_hex}, timeout=20)
        
        if res.status_code == 200:
            log_event("Sweep_Execution", "SWEEPER", f"SUCCESS: Swept {payout_value_sats} sats to secure deposit vault.")
        else:
            log_event("Sweep_Failure", "SWEEPER", f"Network pool rejected signature: {res.text}")
            
    except Exception as e:
        log_event("Error_Log", "SWEEPER", f"Execution script fault: {str(e)}")

def main():
    log_event("System_Log", "ENGINE", "====================================================")
    log_event("System_Log", "ENGINE", "MONDAY SovereignCore Core Engine Active...")
    log_event("System_Log", "ENGINE", "====================================================")

    if not PRIVATE_KEY_WIF or not DEPOSIT_DESTINATION:
        log_event("CRITICAL", "ENGINE", "Halted: Verification variables are completely empty.")
        return

    while True:
        payload, error = scan_network_matrix(ZPUB_STRING)
        if payload:
            for target_node in payload.get("addresses", []):
                if target_node.get("final_balance", 0) > 0:
                    execute_automated_sweep(target_node.get("address"))
        
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log_event("System_Log", "ENGINE", "Loop safely parked.")
        sys.exit(0)