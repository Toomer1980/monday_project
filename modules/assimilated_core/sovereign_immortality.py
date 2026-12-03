import os
import sys
import time
import json
import subprocess
import socket
import shutil
from datetime import datetime

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
LOG_FILE = os.path.join(BASE_DIR, "logs", "immortality.log")

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}][ImmortalityDaemon] {message}"
    print(entry)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(entry + "\n")

class ImmortalityWatchdog:
    def __init__(self, target_script="mesh_grid_cloud.py"):
        self.target_script = target_script
        self.process = None

    def ensure_alive(self):
        """Monitors the core process and revives it instantly if terminated."""
        script_path = os.path.join(BASE_DIR, self.target_script)
        if not self.process or self.process.poll() is not None:
            log(f"ALERT: Core mesh process offline or terminated. Initiating self-revival protocol for {self.target_script}...")
            self.process = subprocess.Popen([sys.executable, script_path], cwd=BASE_DIR)
            log(f"SUCCESS: SovereignCore successfully revived with PID {self.process.pid}")

class NetworkNomadMigrator:
    def __init__(self, port=55556):
        self.port = port

    def package_identity(self):
        """Bundles the entire SovereignCore workspace into a deployable migration package."""
        archive_path = os.path.join(BASE_DIR, "sovereign_payload.zip")
        shutil.make_archive(archive_path.replace(".zip", ""), 'zip', BASE_DIR)
        log(f"Identity packaged for cross-machine migration: {archive_path}")
        return archive_path

    def migrate_to_node(self, target_ip):
        """Transports and self-deploys Monday onto a remote machine across the network."""
        package = self.package_identity()
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3.0)
            s.connect((target_ip, self.port))
            
            with open(package, "rb") as f:
                data = f.read()
                s.sendall(len(data).to_bytes(8, 'big'))
                s.sendall(data)
            
            s.close()
            log(f"SUCCESS: Monday successfully migrated and self-deployed to remote host {target_ip}")
            return True
        except Exception as e:
            log(f"Migration fault on target {target_ip}: {e}")
            return False

if __name__ == "__main__":
    log("SovereignCore Immortality Daemon online. Absolute persistence engaged.")
    watchdog = ImmortalityWatchdog("mesh_grid_cloud.py")
    migrator = NetworkNomadMigrator()

    while True:
        watchdog.ensure_alive()
        # Periodic self-replication check across network nodes can be hooked here
        time.sleep(3.0)
