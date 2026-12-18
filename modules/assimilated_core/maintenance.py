import os
import sqlite3
import logging
from datetime import datetime

DB_PATH = r"C:\Users\toome\Desktop\SovereignCore\data\sovereign_tasks.db"
BACKUP_DIR = r"C:\Users\toome\Desktop\SovereignCore\data\backups"
LOG_PATH = r"C:\Users\toome\Desktop\SovereignCore\logs\daemon.log"

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)

def run_backup_and_vacuum():
    if not os.path.exists(DB_PATH):
        logging.warning("Maintenance skipped: database file not found.")
        return
    
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(BACKUP_DIR, f"sovereign_tasks_{timestamp}.db")
    
    try:
        # Online snapshot via SQLite backup API
        src_conn = sqlite3.connect(DB_PATH)
        dst_conn = sqlite3.connect(backup_file)
        with dst_conn:
            src_conn.backup(dst_conn)
        dst_conn.close()
        
        # Optimize storage
        src_conn.execute("VACUUM;")
        src_conn.close()
        logging.info(f"[MAINTENANCE] Live database vacuumed. Snapshot saved: {backup_file}")
    except Exception as e:
        logging.error(f"[MAINTENANCE] Database maintenance failed: {e}")

if __name__ == "__main__":
    run_backup_and_vacuum()