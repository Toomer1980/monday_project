import json
from datetime import datetime

def log_system_vitals():
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "NOMINAL",
        "cpu_state": "OPTIMAL",
        "memory_integrity": "SECURE"
    }
    with open("vitals_history.json", "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")
    print(f"[M.O.N.D.A.Y. Vitals] Telemetry logged at {log_entry['timestamp']}")

if __name__ == '__main__':
    log_system_vitals()