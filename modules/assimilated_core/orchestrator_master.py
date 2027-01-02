import subprocess
import sys
from pathlib import Path

BASE = Path(r'C:\Users\toome\Desktop\SovereignCore')
# Updated list to match your actual file names
modules = ['monitor.py', 'vault_manager.py', 'orchestrator.py', 'monday_hud.py']

print(f"--- [ORCHESTRATOR] Aligning confirmed modules in: {BASE}")
for mod in modules:
    target = BASE / mod
    if target.is_file():
        subprocess.Popen([sys.executable, str(target)], creationflags=subprocess.CREATE_NEW_CONSOLE)
        print(f"--- [STARTED] {mod}")
    else:
        print(f"--- [MISSING] {mod}")