import json
import os
import time
import traceback
from wallet_sync import update_wallet_ledger
from ollama_bridge import query_local_llm
from telemetry_logger import log_telemetry
from snapshot_manager import create_state_snapshot
from security_auditor import audit_workspace
from api_gateway import get_gateway_status
from agent_bus import broadcast_message
from self_healing import check_system_health
from dashboard_ui import render_dashboard

STATE_FILE = "sovereign_state.json"
ERROR_LOG = "error.log"

def log_error(err_msg):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(ERROR_LOG, 'a') as f:
        f.write(f"[{timestamp}] ERROR: {err_msg}\n")

def handle_custom_command(cmd, state):
    print(f"[+] Master Worker Dispatch: '{cmd}'")
    if cmd == "wallet sync":
        update_wallet_ledger()
    elif cmd.startswith("ollama:"):
        prompt = cmd.split("ollama:")[1].strip()
        query_local_llm(prompt)
    elif cmd == "telemetry check":
        log_telemetry()
    elif cmd == "snapshot":
        create_state_snapshot()
    elif cmd == "audit":
        audit_workspace()
    elif cmd == "gateway status":
        get_gateway_status()
    elif cmd.startswith("broadcast:"):
        msg = cmd.split("broadcast:")[1].strip()
        broadcast_message("SovereignMaster", msg)
    elif cmd == "heal":
        check_system_health()
    elif cmd == "dashboard":
        render_dashboard()
    else:
        print(f"[?] Unknown command: '{cmd}'")

def process_queue():
    if not os.path.exists(STATE_FILE): return
    try:
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
    except Exception as e:
        log_error(str(e))
        return

    queue = state.get("command_queue", [])
    if not queue: return

    for cmd in queue:
        try:
            handle_custom_command(cmd, state)
        except Exception as e:
            log_error(f"Error in '{cmd}': {e}")

    try:
        state["command_queue"] = []
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=4)
    except Exception as e:
        log_error(f"Failed to clear queue: {e}")

if __name__ == "__main__":
    print("[*] SovereignCore Final Master Orchestration Daemon Active...")
    while True:
        try:
            process_queue()
            check_system_health()
        except Exception as e:
            log_error(f"Loop error: {e}")
        time.sleep(2)
