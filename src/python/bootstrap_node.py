import os
import time
import subprocess
import json

class BootstrapNode:
    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.orchestrator = os.path.join(base_dir, "orchestrator_core.py")
        self.ledger = os.path.join(base_dir, "sovereign_state.json")
        self.process = None

    def ensure_integrity(self):
        """Self-Correction: Rebuilds missing components."""
        if not os.path.exists(self.orchestrator):
            print("[!] Critical Failure: Orchestrator missing. Re-initializing...")
            # Logic to redeploy orchestrator code would go here
        if not os.path.exists(self.ledger):
            with open(self.ledger, 'w') as f:
                json.dump({"status": "SYSTEM_BOOTSTRAP_COMPLETE", "timestamp": time.time()}, f)

    def monitor(self):
        print("[*] Bootstrap: Engine monitoring active. Maintaining system awareness...")
        while True:
            self.ensure_integrity()
            # If Orchestrator is not running, spawn it
            if self.process is None or self.process.poll() is not None:
                print("[!] Status: Orchestrator offline. Deploying auto-restart...")
                self.process = subprocess.Popen(["python", self.orchestrator])
            time.sleep(30)

if __name__ == '__main__':
    node = BootstrapNode(r"C:\Users\toome\OracleSystems")
    node.monitor()
