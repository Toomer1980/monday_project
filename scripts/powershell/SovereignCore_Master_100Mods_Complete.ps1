# Set your local project root folder here
$ProjectFolder = "$HOME\Desktop" 

Set-Location -Path ""C:\Users\toome""

@'
import os
import sqlite3
import sys

# Path to Monday's database
db_path = os.path.expanduser("~/MondayAI/monday_memory.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Ensure codebase table exists
cursor.execute("""
    CREATE TABLE IF NOT EXISTS project_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_path TEXT UNIQUE,
        file_content TEXT
    )
""")
conn.commit()

def sync_codebase(root_dir):
    print(f"Scanning directory: {root_dir}")
    count = 0
    valid_extensions = ('.py', '.ps1', '.sh', '.txt', '.json', '.md')

    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.endswith(valid_extensions):
                full_path = os.path.join(dirpath, filename)
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                    cursor.execute("""
                        INSERT INTO project_files (file_path, file_content)
                        VALUES (?, ?)
                        ON CONFLICT(file_path) DO UPDATE SET file_content=excluded.file_content
                    """, (full_path, content))
                    count += 1
                except Exception as e:
                    print(f"Skipping {full_path}: {e}")

    conn.commit()
    print(f"\nSuccess! Synced {count} files directly into Monday's database memory.")

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    sync_codebase(target)
'@ | Out-File -FilePath "$HOME\MondayAI\sync_files.py" -Encoding utf8

# Execute the sync script against your code folder
python "$HOME\MondayAI\sync_files.py" "$ProjectFolder"