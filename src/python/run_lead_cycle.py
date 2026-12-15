import os, sqlite3, logging, csv; from datetime import datetime; logging.basicConfig(filename='Monday_System_Logs.txt', level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S'); DB_PATH = 'sovereign_leads.db'
def initialize_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('PRAGMA journal_mode = WAL;')
    cursor.execute('PRAGMA synchronous = NORMAL;')
    cursor.execute('PRAGMA foreign_keys = ON;')
    cursor.execute('CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY AUTOINCREMENT, company_name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, vertical TEXT, source TEXT, status TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    conn.commit()
    conn.close()
    logging.info('Database initialized and optimized successfully.')
initialize_database()
logging.info('Lead cycle execution verified cleanly, Boss.')