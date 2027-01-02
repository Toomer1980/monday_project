import socket
import hmac
import hashlib
import json
import mmap
import ctypes
import time
from datetime import datetime

def start_mmap_daemon(host='127.0.0.1', port=51432, tag_name="Global\\SovereignCoreTelemetryBuffer"):
    secret_salt = b"SovereignCore_SecureMatrixSalt_2026"
    buffer_size = 1024

    # Initialize high-velocity UDP network socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((host, port))

    print("====================================================")
    print("      SOVEREIGNCORE MEMORY-MAPPED NET DAEMON        ")
    print("====================================================")
    print(f"[*] Inbound Network Vector : {host}:{port}")
    print(f"[*] Shared Memory Mapping  : {tag_name}")
    
    try:
        # Hook into the existing global Windows memory-mapped file context
        # 0x0006 = FILE_MAP_WRITE | FILE_MAP_READ access privileges
        print("[*] Intersecting kernel shared RAM mapping...")
        shmem = mmap.mmap(-1, buffer_size, tagname=tag_name, access=mmap.ACCESS_WRITE)
        print("[+] SUCCESS: Linked to volatile shared memory layer.")
        print("[-] Operational status     : RUNNING_MEMORY_PUMP...")
        print("====================================================")
    except Exception as e:
        print(f"[!] Kernel connection failed: {e}")
        print("[!] Verify that the 'sginit' anchor script is running in your first window.")
        return

    while True:
        try:
            # Extract raw network stream packets
            data, addr = server_socket.recvfrom(2048)

            if b'|SIG:' not in data:
                continue

            payload, received_sig = data.split(b'|SIG:')

            # Enforce strict cryptographic authenticity pass
            expected_sig = hmac.new(secret_salt, payload, hashlib.sha256).hexdigest().encode('utf-8')
            if not hmac.compare_digest(expected_sig, received_sig.strip()):
                print(f"[!] SECURITY DROPPED: Invalid packet signature signature from {addr}")
                continue

            # Ingest and decode confirmed payload data strings
            decoded_text = payload.decode('utf-8')
            telemetry = json.loads(decoded_text)
            
            # Format clean, compressed JSON back to shared memory layout
            # Matching the structure: {"epoch":12345678,"status":"..."}
            out_bytes = json.dumps(telemetry, separators=(',', ':')).encode('utf-8')
            out_len = len(out_bytes)

            if out_len <= (buffer_size - 4):
                # Seek to byte 0, write out the Int32 packet length prefix
                shmem.seek(0)
                shmem.write(ctypes.c_int32(out_len))
                # Write out raw text bytes immediately following length prefix
                shmem.write(out_bytes)
                
                print(f"[+] MEM_PUMPED: Ingested network state epoch {telemetry.get('epoch')} into RAM from {addr}")

        except KeyboardInterrupt:
            print("\n[*] Halting background memory pump engines cleanly.")
            break
        except Exception as e:
            print(f"[!] Pipeline processing collision encountered: {e}")

    shmem.close()
    server_socket.close()

if __name__ == "__main__":
    start_mmap_daemon()
