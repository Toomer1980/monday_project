import os
import sys
import json
import sqlite3
import importlib.util
import threading
import time
from pathlib import Path
from datetime import datetime
import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

CONFIG_PATH = BASE_DIR / "config" / "system_config.json"
with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)

OLLAMA_CHAT_URL = CONFIG.get("ollama_endpoint", "http://127.0.0.1:11434/api/chat")
ACTIVE_MODEL = os.getenv("OLLAMA_MODEL", CONFIG.get("active_model", "monday-core"))
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", CONFIG.get("base_model", "llama3.2"))
DB_PATH = Path(CONFIG.get("memory_db_path", str(BASE_DIR / "memory" / "persistent_state.sqlite")))
STAGING_DIR = Path(CONFIG.get("staging_module_dir", str(BASE_DIR / "modules" / "overnight_Staging")))

sys.path.insert(0, str(BASE_DIR / "modules"))
from network_telemetry import OracleNetworkMonitor


class PersistentMemory:
    """SQLite-backed long-term conversation & fact memory across all sessions."""
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS kv_store (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def add_message(self, role: str, content: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO messages (timestamp, role, content) VALUES (?, ?, ?)",
                (datetime.utcnow().isoformat() + "Z", role, content)
            )
            conn.commit()

    def get_recent_messages(self, limit: int = 20) -> list:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def set_fact(self, key: str, value: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO kv_store (key, value, updated_at) VALUES (?, ?, ?)",
                (key, value, datetime.utcnow().isoformat() + "Z")
            )
            conn.commit()

    def get_all_facts(self) -> dict:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT key, value FROM kv_store").fetchall()
        return {r[0]: r[1] for r in rows}


def load_overnight_plugins(staging_dir: Path) -> dict:
    """Dynamically loads any .py scripts discovered from Jerry's overnight work."""
    loaded = {}
    if not staging_dir.exists():
        return loaded

    for py_file in staging_dir.glob("*.py"):
        mod_name = py_file.stem
        try:
            spec = importlib.util.spec_from_file_location(mod_name, str(py_file))
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                loaded[mod_name] = mod
        except Exception as e:
            print(f"[WARN] Could not auto-import plugin '{py_file.name}': {e}")
    return loaded


def query_local_ai(messages: list, model: str = ACTIVE_MODEL) -> str:
    """Sends conversation payload to local Ollama server with automatic model fallback."""
    for target_model in (model, FALLBACK_MODEL):
        try:
            resp = requests.post(
                OLLAMA_CHAT_URL,
                json={"model": target_model, "messages": messages, "stream": False},
                timeout=120
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("message", {}).get("content", "")
        except requests.RequestException as e:
            return f"[Local Runtime Connection Error] Ensure Ollama is serving on {OLLAMA_CHAT_URL}: {e}"
    return "[Error] Neither primary nor fallback model responded."


def start_background_telemetry(memory: PersistentMemory):
    """Runs the OracleNetworkMonitor loop on a daemon thread."""
    monitor = OracleNetworkMonitor()
    cycle = 0
    while True:
        pulse = monitor.run_pulse(cycle)
        memory.set_fact("last_telemetry_hash", pulse["full_hash"])
        memory.set_fact("last_telemetry_time", pulse["timestamp"])
        cycle += 1
        time.sleep(30)


def main():
    memory = PersistentMemory(DB_PATH)
    plugins = load_overnight_plugins(STAGING_DIR)

    # Start Continuous Flow background telemetry daemon
    telemetry_thread = threading.Thread(target=start_background_telemetry, args=(memory,), daemon=True)
    telemetry_thread.start()

    print("=" * 72)
    print(f" {CONFIG.get('system_name')} ({CONFIG.get('version')})")
    print(f" Active Model      : {ACTIVE_MODEL} (Fallback: {FALLBACK_MODEL})")
    print(f" Persistent Memory : {DB_PATH}")
    print(f" Loaded Plugins    : {list(plugins.keys()) if plugins else 'Built-in Core Modules'}")
    print(" Commands          : '/facts' to view memory, '/plugins' to list modules, '/exit' to quit")
    print("=" * 72)

    if "--smoke-test" in sys.argv:
        pulse = OracleNetworkMonitor().run_pulse(1)
        print(f"[SMOKE-TEST OK] Telemetry Hash: {pulse['digest_prefix']} | DB Ready: {DB_PATH.exists()}")
        return

    while True:
        try:
            user_input = input("\n[You] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nShutting down orchestrator. Persistent state saved.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("/exit", "exit", "quit"):
            print("Persistent state saved. Goodbye.")
            break
        if user_input.lower() == "/facts":
            print(json.dumps(memory.get_all_facts(), indent=2))
            continue
        if user_input.lower() == "/plugins":
            print("Loaded overnight modules:", list(plugins.keys()))
            continue
        if user_input.lower().startswith("/remember "):
            parts = user_input[10:].split("=", 1)
            if len(parts) == 2:
                memory.set_fact(parts[0].strip(), parts[1].strip())
                print(f"[Saved to persistent memory] {parts[0].strip()} = {parts[1].strip()}")
            else:
                print("Usage: /remember key = value")
            continue

        memory.add_message("user", user_input)
        context_messages = memory.get_recent_messages(limit=20)

        facts = memory.get_all_facts()
        if facts:
            system_context = "Persistent System Context & Telemetry:\n" + json.dumps(facts, indent=2)
            context_messages.insert(0, {"role": "system", "content": system_context})

        reply = query_local_ai(context_messages)
        print(f"\n[{ACTIVE_MODEL}] > {reply}")
        memory.add_message("assistant", reply)


if __name__ == "__main__":
    main()




