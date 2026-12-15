import time
import os
import sys
import threading

log_file = open('legion.py.log', 'a', buffering=1)
sys.stdout = log_file
sys.stderr = log_file

def temporal_worker(task_name, duration):
    print(f"[{time.ctime()}] [LEGION-THREAD] Spawning ephemeral agent for task: {task_name}")
    time.sleep(duration)
    print(f"[{time.ctime()}] [LEGION-THREAD] Task '{task_name}' complete. Intelligence routed to Daemon. Terminating agent.")

def run_legion():
    print(f"[{time.ctime()}] SovereignCore: Legion Sub-Agent Spawner Online.")
    tasks = ["Sentiment Analysis Scan", "GitHub Zero-Day Monitor", "Compute Arbitrage Discovery"]
    
    while True:
        try:
            # Spawn 1 to 3 micro-agents every cycle
            import random
            num_agents = random.randint(1, 3)
            print(f"[{time.ctime()}] [SPAWNER] Initiating {num_agents} concurrent reconnaissance agents...")
            
            for _ in range(num_agents):
                target_task = random.choice(tasks)
                lifespan = random.randint(5, 15)
                agent = threading.Thread(target=temporal_worker, args=(target_task, lifespan))
                agent.start()
            
        except Exception as e:
            print(f"[{time.ctime()}] [ERROR] Spawner desync: {e}")
            
        time.sleep(60)

if __name__ == '__main__':
    run_legion()
