import time
import os
import json
from datetime import datetime

WORKSPACE = r"C:\Users\toome\Desktop\SovereignCore"
QUEUE_DIR = os.path.join(WORKSPACE, "tasks", "queue")
COMPLETED_DIR = os.path.join(WORKSPACE, "tasks", "completed")

def process_tasks():
    if not os.path.exists(QUEUE_DIR):
        return
    files = [f for f in os.listdir(QUEUE_DIR) if f.endswith(".json")]
    for file_name in files:
        task_path = os.path.join(QUEUE_DIR, file_name)
        print(f"[*] Autonomous Engine executing task: {file_name}")
        try:
            with open(task_path, "r") as f:
                task_data = json.load(f)
            result = {"status": "success", "executed_at": datetime.now().isoformat(), "payload": task_data}
            completed_path = os.path.join(COMPLETED_DIR, file_name)
            with open(completed_path, "w") as f:
                json.dump(result, f, indent=4)
            os.remove(task_path)
            print(f"[+] Task {file_name} completed.")
        except Exception as e:
            print(f"[!] Error processing task {file_name}: {e}")

if __name__ == "__main__":
    print("[*] Autonomous Loop Active.")
    while True:
        process_tasks()
        time.sleep(5)
