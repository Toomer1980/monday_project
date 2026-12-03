import sqlite3
import os

DB_PATH = r"C:\Users\toome\Desktop\SovereignCore\sovereign_memory.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_base (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            topic TEXT,
            content TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_entry(category, topic, content):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO knowledge_base (category, topic, content) VALUES (?, ?, ?)",
                   (category, topic, content))
    conn.commit()
    conn.close()

def search_memory(query):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT category, topic, content FROM knowledge_base WHERE content LIKE ?", (f"%{query}%",))
    results = cursor.fetchall()
    conn.close()
    return results

if __name__ == "__main__":
    init_db()
    add_entry("EMT", "Unit 6 Exam", "Scored 86% on emergency medical protocols test.")
    add_entry("Crypto", "Bitcoin Ledger", "Mempool API tracking initialized for wallet verification.")
    add_entry("Japanese", "Vocab", "Focusing on verbal delivery cadences and kana drill matrix.")
    print("[VECTOR MEMORY] Database initialized and seeded successfully.")
