import json
import os

STATE_FILE = "sovereign_state.json"

def render_dashboard():
    if not os.path.exists(STATE_FILE):
        return
    try:
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
            
        print("\n" + "="*50)
        print(" SOVEREIGNCORE SYSTEM DASHBOARD (FINAL STATE)")
        print("="*50)
        agents = state.get("agents", {})
        for agent_name, details in agents.items():
            status = details.get("status", "Unknown")
            print(f" [+] {agent_name}: {status}")
        print("="*50 + "\n")
    except Exception as e:
        pass

if __name__ == "__main__":
    render_dashboard()
