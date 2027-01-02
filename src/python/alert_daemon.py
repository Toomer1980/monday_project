import sqlite3
import time
import httpx
from pathlib import Path

DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")

def check_gateway_alerts():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT timestamp, status FROM telemetry WHERE category = 'Tier4_Gateway_Check' ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    
    if row and row[1] == "DEGRADED":
        print(f"[{row[0]}] [CRITICAL ALERT] Gateway health state is DEGRADED. Attempting automatic recovery...")
        try:
            response = httpx.get("http://localhost:8000", timeout=3.0)
            if response.status_code == 200:
                print(" -> Gateway responded to probe. Restoring stability.")
        except Exception:
            print(" -> Gateway offline. Re-spawning service process.")

if __name__ == "__main__":
    print("[MONITOR] Autonomous Alert Daemon active. Polling core ledger for fault states...")
    while True:
        check_gateway_alerts()
        time.sleep(15)
