import threading
import time
import json
import os

LEDGER_PATH = r"C:\Users\toome\OracleSystems\aetheric_ledger.json"
BRIDGE_SIGNAL_PATH = r"C:\Users\toome\OracleSystems\bridge_signal.json"

def listen_remote_nodes():
    """Background listener executing a parallel scan for cross-platform interface flags."""
    print("[Node Bridge]: High-velocity thread initialized. Scanning for mobile array handshake...")
    while True:
        try:
            if os.path.exists(BRIDGE_SIGNAL_PATH):
                with open(BRIDGE_SIGNAL_PATH, 'r', encoding='utf-8') as f:
                    signal_data = json.load(f)
                
                print(f"\n[Node Bridge Alert]: Remote hook detected from workspace '{signal_data.get('source', 'UNKNOWN')}'")
                
                # Append external frame directly to the ledger
                if os.path.exists(LEDGER_PATH):
                    with open(LEDGER_PATH, 'r+', encoding='utf-8') as lf:
                        ledger_data = json.load(lf)
                        signal_data["bridged_at"] = time.time()
                        ledger_data["entries"].append({
                            "entry_id": "BRIDGE-RX",
                            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "epoch": time.time(),
                            "workspace": "cross_platform_sync",
                            "telemetry": signal_data
                        })
                        lf.seek(0)
                        json.dump(ledger_data, lf, indent=4)
                        lf.truncate()
                
                # Consume the signal flag to prevent loop duplication
                os.remove(BRIDGE_SIGNAL_PATH)
                print("[Node Bridge]: Telemetry integrated into ledger. Returning to background scanning mode.\nM.O.N.D.A.Y. > ", end="", flush=True)
                
        except Exception as e:
            pass
        time.sleep(1.618)  # Fibonacci latency interval to prevent thread spiking

def spawn_bridge():
    bridge_thread = threading.Thread(target=listen_remote_nodes, daemon=True)
    bridge_thread.start()

if __name__ == '__main__':
    spawn_bridge()
    print("[System]: Bridge sequence compiled.")
    while True:
        time.sleep(1)
