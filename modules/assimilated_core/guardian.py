import subprocess, time

SERVICES = [
    'central_hub.py', 
    'telemetry_stream.py', 
    'monitor.py', 
    'rebalancer.py', 
    'revenue_manager.py', 
    'dark_node.py', 
    'command_console.py',
    'prediction_engine.py',
    'recursive_optimizer.py',
    'reasoning_engine.py',
    'monday_node.py'
]

procs = {}

print("[!] SENTINEL MESH: Exponential Upgrade Complete.")

while True:
    for s in SERVICES:
        if s not in procs or procs[s].poll() is not None:
            procs[s] = subprocess.Popen(['python', f'C:\\Users\\toome\\Desktop\\SovereignCore\\{s}'])
    time.sleep(2)
