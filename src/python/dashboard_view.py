import json
import os
import time
import sys

def clear_terminal():
    os.system('cls' if os.name == 'nt' else 'clear')

def read_ledger_state(state_file_path):
    if not os.path.exists(state_file_path):
        return None
    try:
        with open(state_file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        # If a race condition somehow occurs during read, return None safely
        return None

def run_dashboard_stream(state_file_path):
    print("[*] Launching Foreground Terminal Dashboard Feed...")
    time.sleep(1)
    
    try:
        while True:
            state_data = read_ledger_state(state_file_path)
            clear_terminal()
            
            print("======================================================================")
            print(" [M.O.N.D.A.Y. Core] Active Monitoring Console Engine                 ")
            print("======================================================================")
            
            if state_data:
                ts = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(state_data.get("timestamp", 0)))
                status = state_data.get("engine_state", "UNKNOWN")
                txid = state_data.get("target_txid", "N/A")
                resp = state_data.get("network_response", "No response cached.")
                
                # Dynamic Status Flag Layout
                if status == "CONFIRMED_LEDGER":
                    status_display = f"\033[92m{status} (UTXO SET LOCKED)\033[0m"
                elif status == "CONFIRMED_MEMPOOL":
                    status_display = f"\033[93m{status} (AWAITING BLOCK MINE)\033[0m"
                else:
                    status_display = f"\033[91m{status}\033[0m"

                print(f" LAST MATRIX MUTATION : {ts}")
                print(f" TARGET DESCRIPTOR    : {txid}")
                print(f" ACTIVE ENGINE STATE  : {status_display}")
                print(f" NETWORK REFLECTION   : {resp}")
            else:
                print(" [-] Waiting for state matrix initialization or reading file slot...")
                
            print("----------------------------------------------------------------------")
            print(" [Ctrl+C] to detach viewer loop process safely.")
            print("======================================================================")
            
            time.sleep(2)
    except KeyboardInterrupt:
        print("\n[*] Dashboard monitor detached smoothly.")

if __name__ == '__main__':
    target_ledger = "C:\\Users\\toome\\OracleSystems\\sovereign_state.json"
    run_dashboard_stream(target_ledger)
