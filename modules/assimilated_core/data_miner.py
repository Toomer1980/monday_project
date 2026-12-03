import time
import os
import json
from datetime import datetime

WORKSPACE = r"C:\Users\toome\Desktop\SovereignCore"
STATE_FILE = os.path.join(WORKSPACE, "sovereign_state.json")

def mine_data():
    print("[*] DataMiner active. Processing local telemetry...")
    # Update sovereign state ledger with miner summary
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                state = json.load(f)
            state.setdefault("agents", {}).setdefault("DataMiner", {})["last_summary"] = f"Mined at {datetime.now().strftime('%H:%M:%S')}"
            with open(STATE_FILE, "w") as f:
                json.dump(state, f, indent=4)
        except Exception:
            pass

if __name__ == "__main__":
    while True:
        mine_data()
        time.sleep(15)
