import threading, subprocess
def run_service(script): subprocess.run(['python', f'C:\\Users\\toome\\Desktop\\SovereignCore\\{script}'])
services = ['telemetry_stream.py', 'monitor.py', 'rebalancer.py', 'revenue_manager.py']
for s in services: threading.Thread(target=run_service, args=(s,), daemon=True).start()
print("[!] SOVEREIGNCORE FULLY AUTONOMOUS. SYSTEMS ONLINE.")
input("Press Enter to initiate Emergency Shutdown...")
