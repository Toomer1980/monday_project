import os
import json
import time
from datetime import datetime

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")

def run_mesh_test():
    os.makedirs(QUEUE_DIR, exist_ok=True)
    os.makedirs(COMPLETED_DIR, exist_ok=True)

    test_task = {
        "action": "mesh_stress_test_vector",
        "parameters": {"load_density": 1000, "priority": "absolute"},
        "timestamp": datetime.now().isoformat()
    }

    task_file = os.path.join(QUEUE_DIR, f"test_task_{int(time.time())}.json")
    with open(task_file, "w", encoding="utf-8") as f:
        json.dump(test_task, f, indent=4)

    print(f"[*] Dispatched test task to queue: {os.path.basename(task_file)}")
    print("[*] Waiting for background mesh worker nodes to process...")

    for i in range(10):
        time.sleep(1)
        completed_files = [f for f in os.listdir(COMPLETED_DIR) if f.endswith(".json")]
        if completed_files:
            print(f"[+] SUCCESS: Mesh nodes processed {len(completed_files)} task(s) successfully!")
            for cf in completed_files[-3:]:
                print(f"    - Completed: {cf}")
            return
    print("[!] Task placed in queue. Ensure background mesh script (mesh_grid_cloud.py) is running.")

if __name__ == "__main__":
    run_mesh_test()
