import os
import json
import sqlite3
import sys
from bs4 import BeautifulSoup

db_path = os.path.expanduser("~/MondayAI/monday_memory.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversation (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        content TEXT NOT NULL
    )
""")
conn.commit()

def parse_and_import(target_dir):
    print(f"Scanning Takeout directory: {target_dir}")
    imported_count = 0

    for root, _, files in os.walk(target_dir):
        for file in files:
            full_path = os.path.join(root, file)

            # Process HTML format
            if file.endswith(".html"):
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        soup = BeautifulSoup(f.read(), "html.parser")
                    content_cells = soup.find_all("div", class_="content-cell")
                    for cell in reversed(content_cells):
                        text = cell.get_text().strip()
                        if text:
                            cursor.execute("INSERT INTO conversation (role, content) VALUES (?, ?)", ("user", text))
                            imported_count += 1
                except Exception as e:
                    print(f"Skipping HTML file {full_path}: {e}")

            # Process JSON / JSONL format
            elif file.endswith(".json"):
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        # First try reading line-by-line (JSON Lines)
                        lines = f.readlines()
                        for line in lines:
                            line = line.strip()
                            if not line:
                                continue
                            try:
                                entry = json.loads(line)
                                text = entry.get("text", "") or entry.get("title", "") or str(entry)
                                if text:
                                    cursor.execute("INSERT INTO conversation (role, content) VALUES (?, ?)", ("user", text))
                                    imported_count += 1
                            except json.JSONDecodeError:
                                pass
                except Exception as e:
                    print(f"Skipping JSON file {full_path}: {e}")

    conn.commit()
    print(f"\nSUCCESS! Successfully imported {imported_count} history entries into monday_memory.db!")

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    parse_and_import(target)
