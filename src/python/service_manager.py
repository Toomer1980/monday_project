import psutil
import subprocess
import time
from pathlib import Path

TARGETS = {
    "stripe_webhook_server.py": "C:\\sovereign_core\\stripe_webhook_server.py",
    "alert_daemon.py": "C:\\sovereign_core\\alert_daemon.py",
    "orchestrator.py": "C:\\sovereign_core\\orchestrator.py",
    "service_manager.py": "C:\\sovereign_core\\service_manager.py"
}

def ensure_singletons():
    print("[MANAGER] Enforcing bulletproof singleton state across M.O.N.D.A.Y. daemons...")
    running_counts = {name: [] for name in TARGETS}
    current_pid = psutil.Process().pid

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = " ".join(proc.info['cmdline']) if proc.info['cmdline'] else ""
            for name, path in TARGETS.items():
                if name in cmdline:
                    running_counts[name].append(proc.info['pid'])
        except Exception:
            pass

    for name, path in TARGETS.items():
        pids = sorted(list(set(running_counts[name])))
        
        # Keep the oldest process as the true singleton, kill all newer duplicates
        if len(pids) > 1:
            print(f" -> Multiple instances of {name} detected ({pids}). Preserving primary PID {pids[0]}, purging duplicates...")
            for p in pids[1:]:
                if p == current_pid:
                    continue
                try:
                    psutil.Process(p).kill()
                    print(f"    Terminated duplicate PID {p}")
                except Exception:
                    pass
        elif len(pids) == 0:
            print(f" -> {name} is offline. Launching singleton instance...")
            subprocess.Popen(
                ["python", path], 
                cwd="C:\\sovereign_core", 
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            )

if __name__ == "__main__":
    while True:
        try:
            ensure_singletons()
        except Exception as e:
            print(f"[ERROR] Service manager iteration fault: {e}")
        time.sleep(15)
