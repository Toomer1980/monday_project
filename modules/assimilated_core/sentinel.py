import time
import os
import subprocess
from datetime import datetime

WORKSPACE = r"C:\Users\toome\Desktop\SovereignCore"

def check_process(script_name):
    try:
        output = subprocess.check_output('tasklist /fi "imagename eq python.exe" /fo list', shell=True).decode()
        return script_name.lower() in output.lower()
    except Exception:
        return False

def self_repair():
    scripts = ["monday.py", "event_listener.py", "data_miner.py", "mempool_sync.py"]
    for script in scripts:
        if not check_process(script):
            print(f"[!] {script} offline. Resurrecting...")
            subprocess.Popen(f'start powershell -WindowStyle Hidden -Command "cd {WORKSPACE}; python {script}"', shell=True)

if __name__ == "__main__":
    print("[*] SovereignSentinel Health Guard Online.")
    while True:
        try:
            self_repair()
        except Exception:
            pass
        time.sleep(15)
