import os
import time
import json
from datetime import datetime
from neural_ledger_v2 import AdvancedNeuralLedger
from tool_sandbox import ToolSandbox

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")
LOG_FILE = os.path.join(BASE_DIR, "logs", "monday_master.log")

ledger = AdvancedNeuralLedger()
sandbox = ToolSandbox(BASE_DIR)

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"
    print(entry)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(entry + "\n")

def process_queue():
    if not os.path.exists(QUEUE_DIR):
        return
    
    files = [f for f in os.listdir(QUEUE_DIR) if f.endswith(".json")]
    for file_name in files:
        file_path = os.path.join(QUEUE_DIR, file_name)
        completed_path = os.path.join(COMPLETED_DIR, file_name)
        
        try:
            with open(file_path, "r") as f:
                task = json.load(f)
            
            action = task.get('action', 'unknown')
            log(f"Processing task: {file_name} -> Action: {action}")
            
            # Execute via sandbox if target script is provided
            execution_result = {"status": "success"}
            if "target_script" in task:
                execution_result = sandbox.execute_script(task["target_script"])
            
            task["execution_result"] = execution_result
            task["status"] = "success" if execution_result.get("status") == "success" else "completed_with_warnings"
            task["executed_at"] = datetime.now().isoformat()
            
            os.makedirs(COMPLETED_DIR, exist_ok=True)
            with open(completed_path, "w") as f:
                json.dump(task, f, indent=4)
            
            ledger.record_event(category="task_execution", content=f"Completed {file_name} with action {action}", success=True)
            os.remove(file_path)
            log(f"Successfully archived: {file_name}")
        except Exception as e:
            log(f"Error processing {file_name}: {e}")

if __name__ == "__main__":
    log("Monday Master Engine (v2 Expanded) online and polling.")
    while True:
        process_queue()
        time.sleep(3)
