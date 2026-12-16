import sqlite3
import os

db_path = os.path.expanduser("~/MondayAI/monday_memory.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("\n=== MONDAY LOCAL DB INSPECTOR ===")

# 1. Total records
cursor.execute("SELECT COUNT(*) FROM conversation")
total_turns = cursor.fetchone()[0]
print(f"Total Conversation Entries: {total_turns}")

# 2. Inspect project files table
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [t[0] for t in cursor.fetchall()]
print(f"Tables Found: {', '.join(tables)}")

if "project_files" in tables:
    cursor.execute("SELECT file_path FROM project_files")
    files = cursor.fetchall()
    print("\n--- Tracked Project Files ---")
    for f in files:
        print(f" - {f[0]}")

# 3. Pull recent assistant/model messages (excluding giant code blocks)
cursor.execute("SELECT role, content FROM conversation WHERE role='model' ORDER BY id DESC LIMIT 10")
recent_replies = cursor.fetchall()

print("\n--- Latest Assistant Summaries/Outputs ---")
for role, content in reversed(recent_replies):
    preview = content[:200].replace('\n', ' ')
    print(f"[{role}]: {preview}...")

