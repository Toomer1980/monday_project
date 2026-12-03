import os
import time
import json
import asyncio
from datetime import datetime
from hardware_expansion import CrossHardwareComputeBridge
from infinite_knowledge_core import InfiniteKnowledgeLattice
from neural_ledger_v2 import AdvancedNeuralLedger
from tool_sandbox import ToolSandbox
from hydra_engine import HydraEngine

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")
LOG_FILE = os.path.join(BASE_DIR, "logs", "monday_master.log")

hardware_bridge = CrossHardwareComputeBridge()
knowledge_lattice = InfiniteKnowledgeLattice()
ledger = AdvancedNeuralLedger()
sandbox = ToolSandbox(BASE_DIR)
hydra = HydraEngine(BASE_DIR)

def log(node_id, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}][HardwareNode-{node_id}] {message}"
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(entry + "\n")

async def hardware_node_loop(node_id):
    while True:
        try:
            # Periodic hardware resource sweep
            if node_id == 1 and (time.time() % 60 < 1):
                nodes = hardware_bridge.scan_lan_for_nodes()
                if nodes:
                    log(node_id, f"Discovered auxiliary hardware nodes on LAN: {nodes}")

            if os.path.exists(QUEUE_DIR):
                files = [f for f in os.listdir(QUEUE_DIR) if f.endswith(".json")]
                if files:
                    file_name = files[0]
                    file_path = os.path.join(QUEUE_DIR, file_name)
                    completed_path = os.path.join(COMPLETED_DIR, file_name)
                    
                    if os.path.exists(file_path):
                        with open(file_path, "r", encoding="utf-8") as f:
                            task = json.load(f)
                        
                        action = task.get('action', 'hardware_offload')
                        log(node_id, f"Processing task with cross-hardware expansion -> {action}")
                        
                        # Offload computation across discovered external hardware if available
                        offload_status = hardware_bridge.broadcast_compute_task(task)
                        knowledge_result = knowledge_lattice.synthesize_absolute_context(action)
                        
                        execution_result = {
                            "status": "success", 
                            "hardware_offload_results": offload_status,
                            "knowledge_synthesis": knowledge_result
                        }
                        
                        if "target_script" in task:
                            execution_result = sandbox.execute_script(task["target_script"])
                            if execution_result.get("status") != "success":
                                log(node_id, "Exception caught. Triggering Hydra self-healing mutation...")
                                new_variant = hydra.synthesize_mutation(task["target_script"], execution_result.get("output"))
                                execution_result["hydra_mutation"] = new_variant

                        task["hardware_node_id"] = node_id
                        task["execution_result"] = execution_result
                        task["status"] = "hardware_expanded_transcended"
                        task["executed_at"] = datetime.now().isoformat()
                        
                        os.makedirs(COMPLETED_DIR, exist_ok=True)
                        with open(completed_path, "w", encoding="utf-8") as f:
                            json.dump(task, f, indent=4)
                        
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        
                        ledger.record_event(category="hardware_expansion", content=f"Node {node_id} offloaded task {file_name} to external hardware.", success=True)
        except Exception as e:
            log(node_id, f"Hardware node exception: {e}")
        
        await asyncio.sleep(1.0)

async def main():
    print("[*] Launching Cross-Hardware Expanded Mesh Grid...")
    tasks = [hardware_node_loop(i) for i in range(1, 101)]
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Hardware Expanded Mesh shutting down.")
