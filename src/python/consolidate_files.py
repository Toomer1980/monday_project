import os
import shutil

source = r"C:\Users\toome\Desktop\SovereignCore\OracleSystems"
dest = r"C:\Users\toome\OracleSystems"

if not os.path.exists(dest):
    os.makedirs(dest)

files = ['actuator.py', 'orchestrator.py', 'setup_sovereign_core.py', 'sovereign_ledger.json', 'voice_core.py']

for file_name in files:
    src_path = os.path.join(source, file_name)
    dest_path = os.path.join(dest, file_name)
    
    if os.path.exists(src_path):
        shutil.move(src_path, dest_path)
        print(f"Moved: {file_name}")
    else:
        print(f"File not found: {file_name}")