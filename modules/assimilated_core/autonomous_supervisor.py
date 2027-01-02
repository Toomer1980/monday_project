import os
import sys
import time
import json
import sqlite3
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
STAGING_DIR = BASE_DIR / "modules" / "overnight_Staging"
LOG_DIR = BASE_DIR / "logs"
DB_PATH = BASE_DIR / "memory" / "persistent_state.sqlite"
VENV_PYTHON = BASE_DIR / ".venv" / "Scripts" / "python.exe"

LOG_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
load_dotenv(BASE_DIR / ".env")

PYTHON_EXE = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

CORE_DAEMONS = [
    "sovereign_production_daemon.py",
    "sovereign_revenue_engine.py",
    "revenue_engine.py",
    "stripe_webhook_server.py"
]

def log_event(msg: str):
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    line = f"[{ts}] [LIVE-SUPERVISOR] {msg}"
    print(line, flush=True)
    with open(LOG_DIR / "live_supervisor_watchdog.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")

def resolve_daemon_path(script_name: str):
    candidate = STAGING_DIR / script_name
    if candidate.exists():
        return candidate
    return None

def run_forever():
    log_event("Launching Oracle Systems LLC Live Production Swarm...")
    processes = {}
    restart_counts = {}

    while True:
        for daemon_name in CORE_DAEMONS:
            script_path = resolve_daemon_path(daemon_name)
            if not script_path:
                continue

            proc = processes.get(daemon_name)
            if proc is None or proc.poll() is not None:
                if proc is not None:
                    exit_code = proc.poll()
                    restart_counts[daemon_name] = restart_counts.get(daemon_name, 0) + 1
                    log_event(f"WARN: {daemon_name} exited (code {exit_code}). Auto-restarting live worker (#{restart_counts[daemon_name]})...")
                else:
                    log_event(f"Starting live production pipeline: {daemon_name}")

                daemon_log = open(LOG_DIR / f"{script_path.stem}_live_prod.log", "a", encoding="utf-8")
                
                new_proc = subprocess.Popen(
                    [PYTHON_EXE, str(script_path.name)],
                    cwd=str(STAGING_DIR),
                    stdout=daemon_log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                )
                processes[daemon_name] = new_proc

        time.sleep(15)

if __name__ == "__main__":
    run_forever()
