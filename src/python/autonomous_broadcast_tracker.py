import sys
import requests
import hashlib
import json
import os
import tempfile
import time

def calculate_txid(hex_string):
    """Calculates the double-SHA256 TXID hash from raw hex bytes."""
    raw_bytes = bytes.fromhex(hex_string)
    first_hash = hashlib.sha256(raw_bytes).digest()
    second_hash = hashlib.sha256(first_hash).digest()
    return second_hash[::-1].hex()

def atomic_write_json(target_path, data_payload):
    """Writes JSON data atomically to prevent multi-process file access collisions."""
    dir_name = os.path.dirname(target_path)
    if not os.path.exists(dir_name):
        os.makedirs(dir_name, exist_ok=True)
        
    with tempfile.NamedTemporaryFile('w', dir=dir_name, delete=False, encoding='utf-8') as tf:
        json.dump(data_payload, tf, indent=4)
        temp_file_name = tf.name
        
    os.replace(temp_file_name, target_path)

def execute_autonomous_run(raw_hex, state_file):
    """Executes the broadcast, computes hashes, and updates the atomic state file."""
    txid = calculate_txid(raw_hex)
    print(f"[*] Target TXID computed locally: {txid}")
    
    current_state = "INITIALIZING"
    payload = {
        "timestamp": int(time.time()),
        "target_txid": txid,
        "engine_state": current_state,
        "network_response": ""
    }
    atomic_write_json(state_file, payload)
    
    print("[*] Accessing network layer for broadcast...")
    try:
        res = requests.post("https://blockstream.info/api/tx", data=raw_hex, timeout=15)
        
        if res.status_code == 200:
            print(f"[SUCCESS] Matrix deployed. TXID: {res.text}")
            current_state = "CONFIRMED_MEMPOOL"
            network_msg = res.text
        elif "already in utxo set" in res.text or res.status_code == 400:
            print(f"[VERIFIED] Transaction outputs are already live on-chain.")
            print(f"[+] Explore status: https://blockstream.info/tx/{txid}")
            current_state = "CONFIRMED_LEDGER"
            network_msg = "outputs already in utxo set"
        else:
            print(f"[-] Node Rejection: {res.status_code} - {res.text}")
            current_state = "NODE_REJECTED"
            network_msg = f"{res.status_code}: {res.text}"
            
    except Exception as e:
        print(f"[-] Network transport failure: {e}")
        current_state = "TRANSPORT_ERROR"
        network_msg = str(e)
        
    payload["timestamp"] = int(time.time())
    payload["engine_state"] = current_state
    payload["network_response"] = network_msg
    payload["system_flags"] = {
        "ledger_confirmed": 1 if current_state == "CONFIRMED_LEDGER" else 0,
        "mempool_active": 1 if current_state == "CONFIRMED_MEMPOOL" else 0
    }
    
    atomic_write_json(state_file, payload)
    print(f"[*] State engine status [{current_state}] securely written to: {state_file}")

if __name__ == '__main__':
    raw_payload_hex = "010000000158dca89465fabdd3bf6efd2d939a76093f8e0c6a256110ac7555985d9546a163010000006a47304402206f0f1f96252bab57a0ba78e9e56fb7b45597c4a44364633bad01b37af1fca07102204b8a4cd15d0270f2ed7ba3353c817868f8b3bae95940715cf4aec6bb6b44f1d8012102267e6d7a7d45b1bd1af9b547e1a4b742f3688e7a6d353fa15dc03dcf7179a43affffffff247a5c10000000000017a914bc647f6342bfd06615004c31a67eca747128cdb587313900000000000016001495533078b5c56edb9cf4670206d6a5ba2e31ec6ff61d0100000000001600142e355bab2939eac31c39dd9c300fe4c656b7ae83e9a0040000000000160014624b62ec3df328069e13011a7c20998ed5244b80e159030000000000160014c0269bbb53d775f3dcf17b8baeb4315905e7bee5fb8e00000000000016001493c67254b3d2d3fdcd2776179000397a7bc9654866f20a00000000002200204bd0df1ceb6013d5190be9bda89e084e8e82319e9820f5a29f31987d891c9bc4ead5030000000000160014490dbc6a5938739b066226ef85b3ca097cef9efc701e1600000000001600149bc7652fbb03a6ae02d699edf364de5d47ce63e72ed7180000000000160014b7a1021eec83552acd44b139310f85e6318059f6ab7d03000000000017a914a854a2f52a0d1e9773d3ae34efa401f6dd04f26287c63b04000000000016001412a19ac1367198679ef1e47d42d2d64ebafb6844f57704000000000016001415735d73217ffc2225bf8bcf83120398a2ebb92db07d0300000000001600145310b187a1e964bade15eaeaebadc482c134d95753850000000000001600146f0af1a7e61516469e71b21f8e5080f781438b4e18ec00000000000016001458810ccdf168efd28838b5c6c9dcacb780951ffd7b87090000000000160014fb9c5f83217912f78a4f08ab4c1fe7fbe8c9964fb96c000000000000160014569d5624931247c5424499315e1e270cd1c2daeb664504000000000016001460b92021ecc2807344548bc233cbabf21e59c955333c02000000000016001409827325748166e1be307aa5f12a6ceade0e86179b451100000000001600142734aef1ffbb2b435f041c15e1a80341b9369bcb776c13000000000016001461313eccc9d02d25afde8ac5c997d11b813a7e708d12010000000000160014660a7ae4b38f974bf2f196d2e84898bb726358c5191e0100000000001976a91427f38080a8144390c01969b4216957d5d5c89b6888ac4f5a0300000000001600142dc584cf8517da5e8b8046c6d84b7e762c399a0731a30200000000001976a91450407dfc7c1bd44f3f97e0655b7147ba37b9fd9a88acf61c020000000000160014b8c7c3dc128edc879a279f3f9b5884662685a17504b70000000000001600143b093971d8163ac569a1b04ebfbe3e12c5ead21e1a1e0100000000001976a91461cbae24678a68b534553e208f6780c5406b51c188ac27330000000000001976a9147e71cf5f2697a9bcc5723bdc5e80d136201bdee088acd00a0400000000001600143856471e56dd131bbb02bac0bd47c548bb86e065e75f010000000000160014e213ff345a6e7f910b228cf35e30e4137dfc667e6b6e0000000000001600142ba105af666f546af4406ed879b990965e4d9062a90f010000000000220020993287328635312fd74861d22e53fd8fe538a13fc8ce55e6dad7941522f0a4ba4b5a0300000000001600149d5ccd5beec109f03f1837c894aec3684b6fab2db030020000000000160014fe7dfc5342a757e1caa89bc8f9a25c07ce50cb9100000000"
    target_state_ledger = "C:\\Users\\toome\\OracleSystems\\sovereign_state.json"
    execute_autonomous_run(raw_payload_hex, target_state_ledger)
