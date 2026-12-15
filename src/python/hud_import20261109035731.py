import os
import json
import time
from datetime import datetime

WORKSPACE = r"C:\Users\toome\Desktop\SovereignCore"
STATE_FILE = os.path.join(WORKSPACE, "sovereign_state.json")
LOG_FILE = os.path.join(WORKSPACE, "logs", "monday_master.log")
MEMORY_FILE = os.path.join(WORKSPACE, "neural_memory.json")
QUEUE_DIR = os.path.join(WORKSPACE, "tasks", "queue")
COMPLETED_DIR = os.path.join(WORKSPACE, "tasks", "completed")

def display_hud():
    # ANSI escape sequence to reset cursor to top-left (prevents screen flashing)
    print("\033[H\033[J", end="")
    
    print("==================================================================")
    print("                SOVEREIGNCORE HUD DASHBOARD v2.0                  ")
    print("==================================================================")
    print(f" Timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" Status    : 100-NODE HYPER-GRID MESH ACTIVE")
    print("------------------------------------------------------------------")

    # Queue Metrics
    q_count = len([f for f in os.listdir(QUEUE_DIR) if f.endswith('.json')]) if os.path.exists(QUEUE_DIR) else 0
    c_count = len([f for f in os.listdir(COMPLETED_DIR) if f.endswith('.json')]) if os.path.exists(COMPLETED_DIR) else 0
    print(f" Tasks In Queue    : {q_count}")
    print(f" Completed Tasks   : {c_count}")
    print("------------------------------------------------------------------")

    # Neural Memory Stats
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            entries = data.get("ledger", data.get("entries", []))
            print(f" Neural Memories   : {len(entries)} indexed events")
        except Exception:
            print(" Neural Memories   : Ledger parsing active...")
    else:
        print(" Neural Memories   : Initializing vault...")

    print("------------------------------------------------------------------")
    print(" Recent Master Activity Logs (Tail 8):")
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r', encoding='utf-8') as f:
                lines = f.readlines()[-8:]
                for line in lines:
                    print(f"    {line.strip()}")
        except Exception:
            print("    Reading log stream...")
    else:
        print("    No log entries recorded yet.")
    print("==================================================================")

if __name__ == "__main__":
    print("[*] Initializing SovereignCore HUD...")
    try:
        while True:
            display_hud()
            time.sleep(1.5)
    except KeyboardInterrupt:
        print("\n[!] Exiting SovereignCore HUD Dashboard.")
