import time
import os
import csv
from pathlib import Path
from datetime import datetime

LEDGER_FILE = Path(r"C:\sovereign_core\ledger\transactions.csv")

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def render_hud():
    while True:
        clear_screen()
        print("=" * 65)
        print("                 M.O.N.D.A.Y. SOVEREIGN CORE HUD                 ")
        print("=" * 65)
        print(f" Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f" Ledger Path: {LEDGER_FILE}")
        print("-" * 65)
        print(" Recent Telemetry & Transactions:")
        print("-" * 65)
        
        if LEDGER_FILE.exists():
            with open(LEDGER_FILE, mode="r") as f:
                reader = list(csv.reader(f))
                recent = reader[-12:] if len(reader) >= 12 else reader
                for row in recent:
                    if len(row) >= 5:
                        print(f" [{row[0]}] | {row[1]:<20} | ID: {row[2]:<18} | Val: {row[3]:<8} | {row[4]}")
                    elif len(row) >= 4:
                        print(f" [{row[0]}] | {row[1]:<20} | ID: {row[2]:<18} | Val: {row[3]}")
        else:
            print(" [WARNING] Ledger file not initialized.")
            
        print("=" * 65)
        print(" Press Ctrl+C to exit HUD view.")
        time.sleep(10)

if __name__ == "__main__":
    try:
        render_hud()
    except KeyboardInterrupt:
        print("\n[INFO] HUD closed.")
