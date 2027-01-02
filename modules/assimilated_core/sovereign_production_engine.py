import os
import sqlite3
import csv
from datetime import datetime

DB_PATH = os.path.join(r"C:\Users\toome\Desktop\SovereignCore", "sovereign_leads.db")

def run_engine():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode = WAL;")
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        INSERT OR IGNORE INTO leads (company_name, email, status)
        VALUES ('Apex Quantum Labs', 'contact@apexquantum.example', 'Active')
    """)
    conn.commit()
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_path = os.path.join(r"C:\Users\toome\Desktop\SovereignCore", f"live_leads_{timestamp}.csv")
    
    cursor.execute("SELECT id, company_name, email, status, created_at FROM leads")
    rows = cursor.fetchall()
    
    with open(export_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Company", "Email", "Status", "Timestamp"])
        writer.writerows(rows)
        
    conn.close()
    print(f"[M.O.N.D.A.Y.] Engine complete. Exported: {export_path}")

if __name__ == "__main__":
    run_engine()
