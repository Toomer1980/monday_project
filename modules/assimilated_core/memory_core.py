import json
import os
import time

MEMORY_FILE = os.path.join(os.path.dirname(__file__), 'sovereign_memory.json')

def initialize_memory():
    if not os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'w') as f:
            json.dump({"archives": []}, f, indent=4)

def store_memory(directive, response):
    initialize_memory()
    with open(MEMORY_FILE, 'r') as f:
        data = json.load(f)
    
    # Append the new cognitive execution with a timestamp
    data["archives"].append({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "directive": directive,
        "strategy_output": response
    })
    
    # Retain only the last 50 deep memories to prevent context bloat
    data["archives"] = data["archives"][-50:]
    
    with open(MEMORY_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def recall_recent_memory(limit=3):
    initialize_memory()
    with open(MEMORY_FILE, 'r') as f:
        data = json.load(f)
    
    if not data["archives"]:
        return "No historical data."
    
    recent = data["archives"][-limit:]
    memory_string = " | ".join([f"[{m['timestamp']}] Directive: {m['directive']} -> Result: {m['strategy_output'][:100]}..." for m in recent])
    return memory_string
