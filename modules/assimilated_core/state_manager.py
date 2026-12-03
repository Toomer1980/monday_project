import json
import os
import time

STATE_FILE = os.path.join(os.path.dirname(__file__), 'sovereign_state.json')

def load_state():
    if not os.path.exists(STATE_FILE):
        # Initialize default framework structure if file is missing
        initial_state = {
            "agents": {
                "HUD": {"status": "Initializing"},
                "Wallet": {"balance": "0.00 BTC", "status": "Offline"},
                "Valuation": {"total_value": ".00", "status": "Offline"},
                "MondayBridge": {"status": "Offline"}
            }
        }
        save_state(initial_state)
        return initial_state
    
    # Simple lock check to prevent concurrent read collisions
    for _ in range(10):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            time.sleep(0.05)
    return {}

def save_state(state):
    for _ in range(10):
        try:
            with open(STATE_FILE, 'w') as f:
                json.dump(state, f, indent=4)
                return True
        except IOError:
            time.sleep(0.05)
    return False

def update_agent_status(agent_name, data_dict):
    state = load_state()
    if "agents" not in state:
        state["agents"] = {}
    if agent_name not in state["agents"]:
        state["agents"][agent_name] = {}
    
    state["agents"][agent_name].update(data_dict)
    save_state(state)
