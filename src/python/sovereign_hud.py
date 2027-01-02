import sqlite3
import time
import os
from pathlib import Path

DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")

def display_hud():
    while True:
        os.system("cls" if os.name == "nt" else "clear")
        print("=================================================================")
        print("                 M.O.N.D.A.Y. SOVEREIGN CORE HUD                 ")
        print("=================================================================")
        print(f" Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f" Ledger DB: {DB_FILE}")
        print("-----------------------------------------------------------------")
        print(" Recent Telemetry Records:")
        print("-----------------------------------------------------------------")
        
        try:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("SELECT timestamp, category, tx_id, value, status FROM telemetry ORDER BY id DESC LIMIT 12")
            rows = cursor.fetchall()
            conn.close()
            
            if rows:
                for row in reversed(rows):
                    print(f" [{row[0]}] | {row[1]:<20} | ID: {row[2]:<22} | Val: {row[3]:<10.2f} | {row[4]}")
            else:
                print(" [INFO] No telemetry records found in SQLite core ledger.")
        except Exception as e:
            print(f" [ERROR] Failed to query telemetry database: {e}")
            
        print("=================================================================")
        print(" Press Ctrl+C to exit HUD view.")
        time.sleep(5)

if __name__ == "__main__":
    try:
        display_hud()
    except KeyboardInterrupt:
        print("\n[INFO] HUD closed.")
