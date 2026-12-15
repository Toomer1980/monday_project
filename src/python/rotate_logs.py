import time
from pathlib import Path

LOG_FILE = Path(r"C:\sovereign_core\sovereign_orchestrator.log")
MAX_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB limit

def rotate():
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_SIZE_BYTES:
        backup = LOG_FILE.with_suffix(".bak")
        if backup.exists():
            backup.unlink()
        LOG_FILE.rename(backup)
        print(f"[ROTATE] Log file exceeded 5MB. Rotated to {backup}")

if __name__ == "__main__":
    rotate()
