import os
import json
import time

STATE_FILE = "sovereign_state.json"
TARGET_DIR = os.getcwd()

def index_workspace():
    py_files = [f for f in os.listdir(TARGET_DIR) if f.endswith('.py')]
    try:
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
            
        state.setdefault("agents", {})["WorkspaceIndexer"] = {
            "status": "Index Complete",
            "tracked_files": len(py_files),
            "file_list": py_files,
            "last_scan": time.strftime('%H:%M:%S')
        }
        
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=4)
        print(f"[*] Workspace Indexer compiled {len(py_files)} local repositories.")
    except Exception as e:
        print(f"[-] Indexer Error: {e}")
