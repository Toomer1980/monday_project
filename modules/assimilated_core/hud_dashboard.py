import os
import json
import time
from datetime import datetime

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
LOG_FILE = os.path.join(BASE_DIR, "logs", "monday_master.log")
MEMORY_FILE = os.path.join(BASE_DIR, "neural_memory.json")
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")

def render_hud():
    os.system('cls' if os.name == 'nt' else 'clear')
    print("==================================================================")
    print("                 SOVEREIGNCORE HUD DASHBOARD v1.0                 ")
    print("==================================================================")
    print(f" Timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" Status    : HYDRA MULTI-WORKER MESH ACTIVE")
    print("------------------------------------------------------------------")
    
    # Queue Metrics
    q_count = len([f for f in os.listdir(QUEUE_DIR) if f.endswith('.json')]) if os.path.exists(QUEUE_DIR) else 0
    c_count = len([f for f in os.listdir(COMPLETED_DIR) if f.endswith('.json')]) if os.path.exists(COMPLETED_DIR) else 0
    print(f" Tasks In Queue    : {q_count}")
    print(f" Completed Tasks   : {c_count}")
    print("------------------------------------------------------------------")
    
    # Ledger Stats
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            entries = data.get("entries", [])
            print(f" Neural Memories   : {len(entries)} indexed events")
        except Exception:
            print(" Neural Memories   : Reading error...")
    else:
        print(" Neural Memories   : Initializing...")
        
    print("------------------------------------------------------------------")
    print(" Recent Activity Logs (Tail 6):")
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()[-6:]
            for line in lines:
                print(f"   {line.strip()}")
    else:
        print("   No logs generated yet.")
    print("==================================================================")

if __name__ == "__main__":
    try:
        while True:
            render_hud()
            time.sleep(2)
    except KeyboardInterrupt:
        print("\n[!] Exiting SovereignCore HUD Dashboard.")
