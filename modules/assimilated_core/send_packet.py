import socket
import hmac
import hashlib
import json
import sys
import time

def transmit_telemetry_packet(epoch=None, status="EXTERNAL_NODE_NOMINAL", host='127.0.0.1', port=51432):
    secret_salt = b"SovereignCore_SecureMatrixSalt_2026"
    
    # Generate unified execution tracking epoch if none provided
    if epoch is None:
        epoch = int(time.time())
        
    # Structure clear text telemetry object
    payload_dict = {
        "epoch": epoch,
        "status": status,
        "identity_node": "SovereignCore_Remote_Worker"
    }
    
    # Serialize to tight JSON string block
    payload_json = json.dumps(payload_dict, separators=(',', ':')).encode('utf-8')
    
    # Compute matching cryptographic verification token
    signature = hmac.new(secret_salt, payload_json, hashlib.sha256).hexdigest().encode('utf-8')
    
    # Assemble raw high-velocity wire packet boundary layout
    wire_packet = payload_json + b"|SIG:" + signature
    
    # Initialize network transport socket
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        client_socket.sendto(wire_packet, (host, port))
        print("====================================================")
        print("       SOVEREIGNCORE TELEMETRY TRANSMITTER NODE     ")
        print("====================================================")
        print(f"[+] Outbound target vector mapped: {host}:{port}")
        print(f"[+] Ingest Payload  : {payload_dict}")
        print(f"[+] HMAC Signature  : {signature.decode('utf-8')}")
        print("[+] VERIFICATION PACKET FIRED SUCCESSFULLY.")
        print("====================================================")
    except Exception as e:
        print(f"[!] Transmission failed across pipeline vector: {e}")
    finally:
        client_socket.close()

if __name__ == "__main__":
    # Allow custom execution status via terminal arguments
    custom_status = sys.argv[1] if len(sys.argv) > 1 else "EXTERNAL_NODE_NOMINAL"
    transmit_telemetry_packet(status=custom_status)
