import json
import os
import time
import traceback

STATE_FILE = "sovereign_state.json"
ERROR_LOG = "error.log"

def log_error(err_msg):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(ERROR_LOG, 'a') as f:
        f.write(f"[{timestamp}] ERROR: {err_msg}\n")

def read_state():
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        log_error(f"Bridge failed to read state: {e}")
        return {}

def update_monday_status(status, last_task):
    state = read_state()
    if not state:
        return
        
    if "agents" not in state:
        state["agents"] = {}
        
    # Preserve existing Monday data, update only status and last_task
    monday_data = state["agents"].get("Monday", {})
    monday_data["status"] = status
    monday_data["last_task"] = last_task
    state["agents"]["Monday"] = monday_data

    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=4)
    except Exception as e:
        log_error(f"Bridge failed to write state: {e}")

def run_bridge_loop():
    print("[*] Monday Direct Interface Bridge Active...")
    update_monday_status("Active (Bridge Online)", "Awaiting internal prompt queue")
    
    while True:
        try:
            # Future Gemini API execution hooks will drop in here
            # to read from the command_queue and process AI requests.
            time.sleep(5)
        except Exception as e:
            log_error(f"Unhandled exception in Bridge loop: {e}")
            time.sleep(5)

if __name__ == "__main__":
    run_bridge_loop()
