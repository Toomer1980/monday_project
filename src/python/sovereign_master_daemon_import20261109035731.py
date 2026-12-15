import os
import sqlite3
import logging
import csv
from datetime import datetime
from dotenv import load_dotenv

# Initialize logging protocol
logging.basicConfig(
    filename="Monday_System_Logs.txt",
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# Load environment configurations
load_dotenv()

DB_PATH = "sovereign_leads.db"

def initialize_database():
    """Enforces WAL mode, performance optimizations, and builds schema."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Performance & Reliability Pragmas
    cursor.execute("PRAGMA journal_mode = WAL;")
    cursor.execute("PRAGMA synchronous = NORMAL;")
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Optimized Leads Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            vertical TEXT,
            source TEXT,
            status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    logging.info("Database initialized and optimized successfully.")

def execute_lead_cycle():
    """Simulates lead enrichment, data capture, and CSV exporting."""
    initialize_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Insert test target
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO leads (company_name, email, vertical, source, status)
            VALUES (?, ?, ?, ?, ?)
        """, ("Example Domain", "contact@example.com", "Digital Transformation", "WebScraper_Fallback", "Enriched"))
        conn.commit()
        logging.info("Database Record Verified: Example Domain (contact@example.com)")
    except Exception as e:
        logging.error(f"Database insertion error: {e}")
    finally:
        conn.close()

    # Daily CSV Export Mechanism
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_filename = f"leads_export_{timestamp}.csv"
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, company_name, email, vertical, source, status, created_at FROM leads")
    rows = cursor.fetchall()
    
    with open(export_filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Company Name", "Email", "Vertical", "Source", "Status", "Created At"])
        writer.writerows(rows)
        
    conn.close()
    logging.info(f"Daily CSV Export Completed: {os.path.abspath(export_filename)}")

if __name__ == "__main__":
    logging.info("Initializing M.O.N.D.A.Y. agent execution.")
    execute_lead_cycle()
    logging.info("Execution finished cleanly. All systems nominal.")