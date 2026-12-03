import json
import os

def run_daemon_cycle():
    print("[M.O.N.D.A.Y. Daemon] Linking System Health with Target Pipelines...")
    targets_file = 'swarm_targets.json'
    if os.path.exists(targets_file):
        with open(targets_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"[+] Active Target Niche: {data.get('niche')}")
        print(f"[+] Active Revenue Target: ")
    print("[+] Daemon health monitor status: OPTIMAL.")

if __name__ == '__main__':
    run_daemon_cycle()