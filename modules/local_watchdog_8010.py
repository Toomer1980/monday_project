import os
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
LAUNCHER = os.path.join(ROOT, "modules", "run_local_8010.py")
LOG_FP = os.path.join(ROOT, "logs", "local_watchdog_8010.log")
os.makedirs(os.path.dirname(LOG_FP), exist_ok=True)


def is_alive():
    try:
        r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=4)
        return r.status_code == 200
    except Exception:
        return False


def main():
    if is_alive():
        return
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with open(LOG_FP, "a", encoding="utf-8", errors="replace") as lf:
        lf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Port 8010 down -> launching {LAUNCHER}\n")
    subprocess.Popen([PYW, LAUNCHER], cwd=ROOT, creationflags=flags)


if __name__ == "__main__":
    main()
