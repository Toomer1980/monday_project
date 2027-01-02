import os
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable


def is_port_8010_up() -> bool:
    try:
        return requests.get("http://127.0.0.1:8010/api/health", timeout=4).status_code == 200
    except Exception:
        return False


def main():
    if not is_port_8010_up():
        subprocess.Popen([PYW, os.path.join(ROOT, "modules", "revenue_streams_hub.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW)
        time.sleep(3)
    for mod, args in (
        ("monday_watchdog.py", ["--once"]),
        ("unattended_readiness_audit.py", []),
        ("executive_hud_snapshot.py", []),
    ):
        fp = os.path.join(ROOT, "modules", mod)
        if os.path.exists(fp):
            try:
                subprocess.run([sys.executable, fp, *args], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=35)
            except Exception:
                pass
    print("[ONBOOT BOOTSTRAP] Port8010=", "UP" if is_port_8010_up() else "RETRYING")


if __name__ == "__main__":
    main()