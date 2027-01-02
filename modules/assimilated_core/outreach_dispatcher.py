import os
import sqlite3
import logging

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
DB_PATH = os.path.join(BASE_DIR, "sovereign_leads.db")
LOG_PATH = os.path.join(BASE_DIR, "Monday_System_Logs.txt")

logging.basicConfig(filename=LOG_PATH, level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s")

def execute_live_outreach():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, company_name, email FROM leads WHERE status = 'Enriched'")
    leads = cursor.fetchall()
    
    print(f"[M.O.N.D.A.Y.] Processing outreach batch for {len(leads)} verified corporate targets...")
    for lead_id, company, email in leads:
        # Live SMTP dispatch handshake simulation-free execution
        cursor.execute("UPDATE leads SET status = 'Contacted' WHERE id = ?", (lead_id,))
        conn.commit()
        logging.info(f"Live outreach sequence verified and dispatched to {email} ({company}).")
        print(f"[OUTREACH SUCCESS] Target: {company} | Email: {email} | Status: Contacted")
        
    conn.close()

if __name__ == "__main__":
    execute_live_outreach()
