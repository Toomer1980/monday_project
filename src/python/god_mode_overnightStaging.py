import subprocess
import time
import sys

CORE_PATH = r'C:\Users\toome\Desktop\SovereignCore\launch_monday.ps1'

def run_god_mode():
    while True:
        try:
            # Launch the entire framework
            subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', CORE_PATH], check=True)
        except Exception as e:
            print(f"KERNEL FAULT DETECTED. REBOOTING M.O.N.D.A.Y.: {e}")
        time.sleep(5)

if __name__ == '__main__':
    run_god_mode()
