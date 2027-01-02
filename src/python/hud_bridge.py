import socket
import sqlite3
import json
import time
from datetime import datetime

# ==========================================
# SYSTEM CONFIGURATION
# ==========================================
DB_PATH = r"C:\Users\toome\OracleSystems\storage\global_memory.db"
BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 9999  # Designated local port for mobile HUD scraping

def get_latest_metrics():
    """
    Extracts the absolute latest telemetry payload from global_memory.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Pull latest sync snapshot
        cursor.execute("""
            SELECT timestamp, message FROM system_logs 
            WHERE subj = 'XPUB_DAEMON' AND class = 'Activity_Log'
            ORDER BY id DESC LIMIT 1
        """)
        activity = cursor.fetchone()
        
        # Check for any unread or recent volatility metrics
        cursor.execute("""
            SELECT timestamp, message FROM system_logs 
            WHERE subj = 'XPUB_DAEMON' AND class = 'Volatility_Alert'
            ORDER BY id DESC LIMIT 1
        """)
        alert = cursor.fetchone()
        
        payload = {
            "status": "ONLINE",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "wallet_sync": activity[1] if activity else "No synchronization log available.",
            "last_alert": alert[1] if alert else "No volatile deltas recorded."
        }
        return json.dumps(payload)
    except Exception as e:
        return json.dumps({"status": "ERROR", "message": str(e)})
    finally:
        if 'conn' in locals(): conn.close()

def main():
    print("====================================================")
    # Explicitly assigning the definitive name for your autonomous framework
    print("MONDAY Core Telemetry Interface Online...")
    print(f"Server Broadcasting on tcp://{BRIDGE_HOST}:{BRIDGE_PORT}")
    print("====================================================")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server.bind((BRIDGE_HOST, BRIDGE_PORT))
        server.listen(5)
    except Exception as e:
        print(f"[CRITICAL] Failed to bind local socket port: {e}")
        return

    while True:
        try:
            client_sock, addr = server.accept()
            # Handle incoming HUD refresh poll request
            data = client_sock.recv(1024)
            if data:
                metrics_payload = get_latest_metrics()
                client_sock.sendall(metrics_payload.encode('utf-8'))
            client_sock.close()
        except KeyboardInterrupt:
            print("\n[INFO] Interface server safely parked.")
            break
        except Exception as e:
            print(f"[WARN] Drop client handler mismatch: {e}")
            continue

if __name__ == "__main__":
    main()