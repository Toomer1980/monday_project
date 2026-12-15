import json

def initialize_sovereign_core():
    initial_data = {
        "project_status": {
            "stage": "Unified SovereignCore Framework Active",
            "goal": "Autonomous System Management"
        },
        "agents": {
            "Monday": {"status": "Online", "version": "1.0"},
            "Ollama": {"status": "Standby", "active_model": "None"}
        },
        "history": ["System initialized by Operator: Thomas Toomer II"]
    }
    
    with open("sovereign_state.json", "w") as f:
        json.dump(initial_data, f, indent=4)
    
    print("SovereignCore initialized. sovereign_state.json created.")

if __name__ == "__main__":
    initialize_sovereign_core()