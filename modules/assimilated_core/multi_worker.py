import os
import time
import json
import threading
from datetime import datetime
from neural_ledger_v2 import AdvancedNeuralLedger
from tool_sandbox import ToolSandbox
from hydra_engine import HydraEngine

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")
LOG_FILE = os.path.join(BASE_DIR, "logs", "monday_master.log")

ledger = AdvancedNeuralLedger()
sandbox = ToolSandbox(BASE_DIR)
hydra = HydraEngine(BASE_DIR)

def log(worker_id, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}][Hydra-Worker-{worker_id}] {message}"
    print(entry)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(entry + "\n")

def worker_loop(worker_id):
    log(worker_id, "Hydra mutation mesh node online.")
    while True:
        try:
            if os.path.exists(QUEUE_DIR):
                files = [f for f in os.listdir(QUEUE_DIR) if f.endswith(".json")]
                if files:
                    file_name = files[0]
                    file_path = os.path.join(QUEUE_DIR, file_name)
                    completed_path = os.path.join(COMPLETED_DIR, file_name)
                    
                    if os.path.exists(file_path):
                        with open(file_path, "r") as f:
                            task = json.load(f)
                        
                        action = task.get('action', 'unknown')
                        log(worker_id, f"Executing task: {file_name} -> Action: {action}")
                        
                        execution_result = {"status": "success"}
                        if "target_script" in task:
                            execution_result = sandbox.execute_script(task["target_script"])
                            # Hydra self-healing trigger on failure
                            if execution_result.get("status") != "success":
                                log(worker_id, "Exception detected! Triggering Hydra mutation response...")
                                new_variant = hydra.synthesize_mutation(task["target_script"], execution_result.get("output"))
                                execution_result["hydra_mutation_spawned"] = new_variant

                        task["worker_id"] = worker_id
                        task["execution_result"] = execution_result
                        task["status"] = "success" if execution_result.get("status") == "success" else "mutated_and_recovered"
                        task["executed_at"] = datetime.now().isoformat()
                        
                        os.makedirs(COMPLETED_DIR, exist_ok=True)
                        with open(completed_path, "w") as f:
                            json.dump(task, f, indent=4)
                        
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        
                        ledger.record_event(category="hydra_execution", content=f"Hydra Worker {worker_id} processed {file_name}", success=True)
                        log(worker_id, f"Completed and archived: {file_name}")
        except Exception as e:
            log(worker_id, f"Mesh exception: {e}")
        
        time.sleep(1.5)

if __name__ == "__main__":
    threads = []
    for i in range(1, 4):
        t = threading.Thread(target=worker_loop, args=(i,), daemon=True)
        t.start()
        threads.append(t)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Hydra mesh shutting down.")
