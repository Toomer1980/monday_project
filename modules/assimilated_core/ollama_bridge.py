import json
import os

STATE_FILE = "sovereign_state.json"

def query_local_llm(prompt):
    try:
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
            
        state.setdefault("agents", {})["Ollama"] = {
            "status": "Processing",
            "active_model": "Llama-3-8b",
            "last_interaction": prompt
        }
        
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=4)
        print(f"[*] Ollama Bridge logged interaction: '{prompt}'")
    except Exception as e:
        pass
