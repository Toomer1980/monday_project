import time
import sqlite3
import requests
from datetime import datetime

# Verified package imports matching local installation
from bitcoin_utils.setup import setup
from bitcoin_utils.utils import to_satoshis
from bitcoin_utils.transactions import Transaction, TxInput, TxOutput
from bitcoin_utils.keys import PrivateKey, P2wpkhAddress

# ==========================================
# SYSTEM CONFIGURATION
# ==========================================
DB_PATH = r"C:\Users\toome\OracleSystems\storage\global_memory.db"

# Security Parameters
PRIVATE_KEY_WIF = "YOUR_PRIVATE_KEY_WIF_HERE" 
DEPOSIT_DESTINATION_ADDRESS = "your_central_deposit_bitcoin_address_here"

def log_to_database(log_class, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO system_logs (class, subj, timestamp, message)
            VALUES (?, 'SWEEPER_BOT', ?, ?)
        """, (log_class, timestamp, message))
        conn.commit()
    except Exception as e:
        print(f"[{timestamp}] [CRITICAL] Internal DB Logging Failure: {e}")
    finally:
        if 'conn' in locals(): conn.close()

def get_live_fee_rate():
    """
    Retrieves recommended sat/vByte fee parameters from the live mempool state.
    """
    try:
        res = requests.get("https://mempool.space/api/v1/fees/recommended", timeout=10)
        if res.status_code == 200:
            # target fastestFee for swift clearing guarantee
            return res.json().get("fastestFee", 15) 
    except Exception as e:
        print(f"[WARN] Fee API unreachable, fallback to baseline: {e}")
    return 15  # Fallback safety baseline rate

def get_unspent_outputs(address):
    endpoint = f"https://blockchain.info/unspent?active={address}"
    try:
        response = requests.get(endpoint, timeout=15)
        if response.status_code == 200:
            return response.json().get("unspent_outputs", []), None
        elif response.status_code == 500: 
            return [], None
        else:
            return None, f"HTTP Error {response.status_code}"
    except Exception as e:
        return None, str(e)

def execute_sweep_deposit(source_address, private_key_wif, destination_address):
    setup('mainnet')
    
    print(f"[*] Scanning source node {source_address} for spendable inputs...")
    utxos, error = get_unspent_outputs(source_address)
    
    if error or not utxos:
        print(f"[-] Sweep bypass: No spendable parameters found on address: {error}")
        return

    priv = PrivateKey.from_wif(private_key_wif)
    pub = priv.get_public_key()
    
    tx_inputs = []
    total_input_value = 0
    
    for utxo in utxos:
        txid = utxo.get("tx_hash_big_endian")
        vout = utxo.get("tx_output_n")
        value = utxo.get("value")
        
        tx_inputs.append(TxInput(txid, vout))
        total_input_value += value

    # Dynamic Weight Estimation (SegWit P2WPKH footprint calculation)
    # 1 input (~68 vBytes) + 1 output (~31 vBytes) + header overhead (~11 vBytes)
    estimated_vbytes = (len(tx_inputs) * 68) + 31 + 11
    current_sat_per_vbyte = get_live_fee_rate()
    dynamic_fee_sats = estimated_vbytes * current_sat_per_vbyte
    
    payout_value_sats = total_input_value - dynamic_fee_sats
    
    print(f"[INFO] Estimating sizes: {estimated_vbytes} vBytes @ {current_sat_per_vbyte} sat/vB. Fee: {dynamic_fee_sats} sats.")

    if payout_value_sats <= 0:
        print("[-] Aborting sweep: Input balance insufficient to cover calculated network fees.")
        return

    tx_output = TxOutput(payout_value_sats, P2wpkhAddress(destination_address).to_script_pub_key())
    tx = Transaction(tx_inputs, [tx_output], has_segwit=True)
    
    for i, utxo in enumerate(utxos):
        script_code = pub.get_segwit_address().to_script_pub_key()
        value = utxo.get("value")
        sig = priv.sign_segwit_input(tx, i, script_code, value)
        tx.signatures.append(sig)
    
    raw_tx_hex = tx.serialize()
    
    print("[+] Broadcasting transaction signature payload to network engine...")
    broadcast_endpoint = "https://blockchain.info/pushtx"
    try:
        res = requests.post(broadcast_endpoint, data={"tx": raw_tx_hex}, timeout=20)
        if res.status_code == 200:
            success_msg = f"SUCCESS: Swept {payout_value_sats} sats from {source_address}. Fee allocated: {dynamic_fee_sats} sats."
            print(f"[+ Telemetry] {success_msg}")
            log_to_database("Sweep_Execution", success_msg)
        else:
            fail_msg = f"Rejection error on broadcast pipeline: {res.status_code} - {res.text}"
            print(f"[-] {fail_msg}")
            log_to_database("Sweep_Failure", fail_msg)
    except Exception as e:
        print(f"[-] Broadcast failure: {e}")

if __name__ == "__main__":
    print("====================================================")
    print("MONDAY SovereignCore Execution Sweeper Online...")
    print("Mode: Dynamic Fee Multi-Input Consolidation Engine")
    print("====================================================")
    
    target_source = "your_monitored_source_address_here"
    
    if PRIVATE_KEY_WIF == "YOUR_PRIVATE_KEY_WIF_HERE":
        print("[CRITICAL] Process Interrupted: Define configuration variables to process live sweeping transactions.")
    else:
        execute_sweep_deposit(target_source, PRIVATE_KEY_WIF, DEPOSIT_DESTINATION_ADDRESS)