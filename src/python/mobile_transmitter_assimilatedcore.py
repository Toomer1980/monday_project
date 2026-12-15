import socket
import hmac
import hashlib
import json
import time
import sys

def fire_signed_packet(status_str, target_host, target_port):
    secret_salt = b"SovereignCore_SecureMatrixSalt_2026"
    
    payload = {
        "epoch": int(time.time()),
        "status": status_str,
        "identity_node": "SovereignCore_Mobile_Termux_Node"
    }
    
    # Compress serialization to prevent frame-boundary splitting across mobile networks
    payload_json = json.dumps(payload, separators=(',', ':')).encode('utf-8')
    signature = hmac.new(secret_salt, payload_json, hashlib.sha256).hexdigest().encode('utf-8')
    wire_packet = payload_json + b"|SIG:" + signature
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.sendto(wire_packet, (target_host, target_port))
        print(f"[+] BROADCAST SUCCESS -> Epoch: {payload['epoch']} | Status: {status_str}")
    except Exception as e:
        print(f"[!] Target vector delivery failure: {e}")
    finally:
        sock.close()

def main():
    # Fall back to localhost loopback if no specific destination host is supplied via arguments
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 51432

    print("====================================================")
    print("      SOVEREIGNCORE MOBILE HUD TRANSMITTER INTERFACE  ")
    print("====================================================")
    print(f"[*] Target Matrix Pipeline Vector: {host}:{port}")
    print("[*] Ready for state engine input string mutations.")
    print("[*] Type 'exit' or use Ctrl+C to terminate session.")
    print("====================================================")

    while True:
        try:
            status_input = input("SovereignCore(Mobile_Node) # ").strip()
            if not status_input:
                continue
            if status_input.lower() == 'exit':
                print("[*] Closing active mobile interface window channel.")
                break
                
            fire_signed_packet(status_input, host, port)
        except (KeyboardInterrupt, EOFError):
            print("\n[*] Terminating mobile interface framework context.")
            break

if __name__ == "__main__":
    main()
