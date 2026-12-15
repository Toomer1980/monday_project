import json
import os
import shutil
import time

STATE_FILE = "sovereign_state.json"
BACKUP_DIR = "snapshots"

def create_state_snapshot():
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
    if not os.path.exists(STATE_FILE):
        return
        
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    backup_path = os.path.join(BACKUP_DIR, f"state_snapshot_{timestamp}.json")
    
    try:
        shutil.copy(STATE_FILE, backup_path)
        print(f"[*] Created state snapshot at {backup_path}")
    except Exception as e:
        print(f"[-] Snapshot failed: {e}")
