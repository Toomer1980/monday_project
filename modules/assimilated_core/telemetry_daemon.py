import socket
import hmac
import hashlib
import json
import os
from datetime import datetime
import time

def start_daemon(host='127.0.0.1', port=51432, db_path=r'C:\Users\toome\Desktop\SovereignCore\state_matrix.db'):
    secret_salt = b"SovereignCore_SecureMatrixSalt_2026"
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((host, port))
    
    print("====================================================")
    print("        SOVEREIGNCORE ASYNC UDP TELEMETRY DAEMON    ")
    print("====================================================")
    print(f"[*] Engine listening on inbound port: {host}:{port}")
    print(f"[*] Target persistent database matrix: {db_path}")
    print("[-] Operational status: AWAITING_NETWORK_STREAM...")
    print("====================================================")

    while True:
        try:
            data, addr = server_socket.recvfrom(2048)
            if b'|SIG:' not in data:
                continue
                
            payload, received_sig = data.split(b'|SIG:')
            expected_sig = hmac.new(secret_salt, payload, hashlib.sha256).hexdigest().encode('utf-8')
            if not hmac.compare_digest(expected_sig, received_sig.strip()):
                print(f"[!] DROPPED: Cryptographic signature mismatch from cluster node {addr}")
                continue
                
            telemetry = json.loads(payload.decode('utf-8'))
            epoch = telemetry.get('epoch', -1)
            status = telemetry.get('status', 'UNKNOWN_BURST')
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            storage_row = f"[ {timestamp} ] [UDP_NET_SYNC] COMMIT_ROW -> Epoch_Index: {epoch} | Node_State: {status} | Integrity: CRYPTO_VERIFIED\n"
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

            with open(db_path, 'a', encoding='utf-8', buffering=1) as db_file:
                db_file.write(storage_row)
                
            print(f"[+] INGESTED: System state tracking epoch {epoch} committed from node {addr}")
            
        except KeyboardInterrupt:
            print("\n[*] Terminating operational network daemon handles cleanly.")
            break
        except Exception as e:
            print(f"[!] Processing pipeline encountered a fault: {e}")
            time.sleep(10)

if __name__ == "__main__":
    start_daemon()
