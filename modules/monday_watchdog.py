import json
import os
import py_compile
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "monday_entity_memory.db")
CHECK_INTERVAL_SEC = 30

SERVICES = [
    {
        "name": "ollama",
        "health_url": "http://127.0.0.1:11434/api/tags",
        "script": None,
        "cmd": ["ollama", "serve"],
    },
    {
        "name": "sovereign_daemon",
        "health_url": "http://127.0.0.1:8000/api/health",
        "script": os.path.join(BASE_DIR, "sovereign_daemon.py"),
        "cmd": [sys.executable, os.path.join(BASE_DIR, "sovereign_daemon.py")],
    },
    {
        "name": "monday_holo_entity",
        "health_url": "http://127.0.0.1:8008/api/entity/status",
        "script": os.path.join(BASE_DIR, "Modules", "monday_holo_entity.py"),
        "cmd": [sys.executable, os.path.join(BASE_DIR, "Modules", "monday_holo_entity.py")],
    },
    {
        "name": "revenue_streams_hub",
        "health_url": "http://127.0.0.1:8010/api/streams/status",
        "script": os.path.join(BASE_DIR, "modules", "revenue_streams_hub.py"),
        "cmd": [sys.executable, os.path.join(BASE_DIR, "modules", "revenue_streams_hub.py")],
    },
]


def log_event(tool_name: str, summary: str):
    now = datetime.now(timezone.utc).isoformat()
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tool_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                summary TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "INSERT INTO tool_audit (ts_utc, tool_name, summary) VALUES (?, ?, ?)",
            (now, tool_name, summary[:500]),
        )


def is_healthy(url: str) -> bool:
    try:
        r = requests.get(url, timeout=2.5)
        return r.status_code == 200
    except Exception:
        return False


def check_once():
    report = {}
    for svc in SERVICES:
        name = svc["name"]
        if is_healthy(svc["health_url"]):
            report[name] = "HEALTHY"
            continue

        script = svc["script"]
        if script:
            if not os.path.exists(script):
                report[name] = f"MISSING_SCRIPT ({script})"
                log_event("watchdog_error", f"{name}: missing {script}")
                continue
            try:
                py_compile.compile(script, doraise=True)
            except Exception as ex:
                report[name] = f"SYNTAX_ERROR ({ex})"
                log_event("watchdog_syntax_block", f"{name}: {ex}")
                continue

        try:
            creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            subprocess.Popen(svc["cmd"], cwd=BASE_DIR, creationflags=creationflags)
            report[name] = "RESTARTED"
            log_event("watchdog_restart", f"Restarted {name} because {svc['health_url']} was unreachable")
        except Exception as ex:
            report[name] = f"RESTART_FAILED ({ex})"
            log_event("watchdog_error", f"{name}: restart failed: {ex}")

    return report


if __name__ == "__main__":
    once = "--once" in sys.argv
    if once:
        res = check_once()
        print(json.dumps({"ts_utc": datetime.now(timezone.utc).isoformat(), "status": res}, indent=2))
        sys.exit(0)

    print(f"[+] SovereignCore Local Watchdog active (polling every {CHECK_INTERVAL_SEC}s). Ctrl+C to stop.")
    while True:
        res = check_once()
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {json.dumps(res)}")
        time.sleep(CHECK_INTERVAL_SEC)