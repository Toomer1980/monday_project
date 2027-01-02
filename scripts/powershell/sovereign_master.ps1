# =================================================================
# M.O.N.D.A.Y. SOVEREIGN CORE - MASTER DEPLOYMENT & EXECUTION ENGINE
# =================================================================

 = "C:\sovereign_core"
 = "\ledger"
New-Item -ItemType Directory -Force -Path  | Out-Null

Write-Host "[MASTER] Initializing Sovereign Core directory structure..." -ForegroundColor Cyan

# 1. Generate Unified Worker Daemon (run_monday.py)
 = "\run_monday.py"
 = @'
import time
import os
import csv
import sqlite3
import logging
import httpx
import shutil
import ctypes
import gc
from datetime import datetime
from pathlib import Path

LEDGER_FILE = Path(r"C:\sovereign_core\ledger\transactions.csv")
DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")
LEDGER_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode = WAL;")
    cursor.execute("PRAGMA synchronous = NORMAL;")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            category TEXT,
            tx_id TEXT,
            value REAL,
            status TEXT
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_telemetry_category_timestamp ON telemetry(category, timestamp);')
    conn.commit()
    conn.close()

init_db()

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]

def record_telemetry(timestamp, category, tx_id, value, status):
    with open(LEDGER_FILE, mode="a", newline="") as f:
        csv.writer(f).writerow([timestamp, category, tx_id, f"{value:.2f}", status])

    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO telemetry (timestamp, category, tx_id, value, status) VALUES (?, ?, ?, ?, ?)",
            (timestamp, category, tx_id, float(value), status)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"SQLite mirror error: {e}")

def run_remediation():
    try:
        gc.collect()
        conn = sqlite3.connect(DB_FILE)
        conn.execute("VACUUM;")
        conn.commit()
        conn.close()
        logging.info("Automated remediation triggered: Garbage collection and DB vacuum executed.")
    except Exception as e:
        logging.error(f"Remediation failure: {e}")

def evaluate_thresholds(mem_load):
    if mem_load >= 90.0:
        logging.warning(f"Memory threshold breach detected ({mem_load}%). Executing auto-heal.")
        run_remediation()

def execute_tier1_cryptoticker():
    try:
        response = httpx.get("https://api.kraken.com/0/public/Ticker?pair=XBTUSD", timeout=10.0)
        data = response.json()
        if "result" in data and "XXBTZUSD" in data["result"]:
            btc_price = float(data["result"]["XXBTZUSD"]["c"][0])
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            tx_id = f"T1-KRAKEN-{int(time.time())}"
            record_telemetry(timestamp, "Tier1_Market_Poll", tx_id, btc_price, "active_spot")
    except Exception as e:
        logging.error(f"Tier 1 API polling vector fault: {e}")

def execute_tier3_mempool_telemetry():
    try:
        response = httpx.get("https://mempool.space/api/v1/fees/recommended", timeout=10.0)
        fees = response.json()
        fast_fee = float(fees.get("fastestFee", 0))
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tx_id = f"T3-MEMPOOL-{int(time.time())}"
        record_telemetry(timestamp, "Tier3_Mempool_Poll", tx_id, fast_fee, "fee_rate")
    except Exception as e:
        logging.error(f"Tier 3 Mempool polling vector fault: {e}")

def execute_tier4_network_heartbeat():
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tx_id = f"T4-GATEWAY-{int(time.time())}"
    try:
        response = httpx.get("http://localhost:8000", timeout=5.0)
        status_val = "ONLINE" if response.status_code == 200 else "DEGRADED"
        record_telemetry(timestamp, "Tier4_Gateway_Check", tx_id, 8000.00, status_val)
    except Exception:
        record_telemetry(timestamp, "Tier4_Gateway_Check", tx_id, 8000.00, "OFFLINE")

def execute_tier5_storage_telemetry():
    try:
        total, used, free = shutil.disk_usage(r"C:\\")
        free_gb = float(free // (2**30))
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tx_id = f"T5-STORAGE-{int(time.time())}"
        record_telemetry(timestamp, "Tier5_Storage_Check", tx_id, free_gb, "GB_free")
    except Exception as e:
        logging.error(f"Tier 5 Storage polling vector fault: {e}")

def execute_tier6_system_telemetry():
    try:
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        mem_load = float(stat.dwMemoryLoad)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tx_id = f"T6-SYSTEM-{int(time.time())}"
        record_telemetry(timestamp, "Tier6_Memory_Check", tx_id, mem_load, "RAM_load_pct")
        evaluate_thresholds(mem_load)
    except Exception as e:
        logging.error(f"Tier 6 System telemetry vector fault: {e}")

if __name__ == "__main__":
    logging.info("M.O.N.D.A.Y. Sovereign Core daemon online.")
    while True:
        try:
            execute_tier1_cryptoticker()
            execute_tier3_mempool_telemetry()
            execute_tier4_network_heartbeat()
            execute_tier5_storage_telemetry()
            execute_tier6_system_telemetry()
            time.sleep(30)
        except Exception as e:
            logging.error(f"Error in background worker loop: {e}")
            time.sleep(10)
'
Set-Content -Path  -Value 

# 2. Generate Stripe Webhook Server (stripe_webhook_server.py)
 = "\stripe_webhook_server.py"
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")

class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/webhook':
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                post_data = self.rfile.read(content_length)
                event = json.loads(post_data)
                
                event_type = event.get("type", "unknown.event")
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                tx_id = f"STRIPE-{int(datetime.now().timestamp())}"
                
                # Log incoming financial event into SQLite telemetry core
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO telemetry (timestamp, category, tx_id, value, status) VALUES (?, ?, ?, ?, ?)",
                    (timestamp, "Stripe_Webhook", tx_id, 1.00, event_type)
                )
                conn.commit()
                conn.close()
                
                print(f"[WEBHOOK] Captured event: {event_type} at {timestamp}")
                
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Webhook received and logged.")
            except Exception as e:
                print(f"[ERROR] Webhook processing fault: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Internal Server Error")
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(('0.0.0.0', 8000), WebhookHandler)
    print("[MONDAY] Stripe Webhook listener active on port 8000...")
    server.serve_forever() = @'
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")

class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/webhook':
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                post_data = self.rfile.read(content_length)
                event = json.loads(post_data)
                
                event_type = event.get("type", "unknown.event")
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                tx_id = f"STRIPE-{int(datetime.now().timestamp())}"
                
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO telemetry (timestamp, category, tx_id, value, status) VALUES (?, ?, ?, ?, ?)",
                    (timestamp, "Stripe_Webhook", tx_id, 1.00, event_type)
                )
                conn.commit()
                conn.close()
                
                print(f"[WEBHOOK] Captured revenue event: {event_type} at {timestamp}")
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Webhook received and logged.")
            except Exception as e:
                print(f"[ERROR] Webhook processing fault: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Internal Server Error")
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(('0.0.0.0', 8000), WebhookHandler)
    print("[MONDAY] Revenue Webhook listener active on port 8000...")
    server.serve_forever()
'
Set-Content -Path  -Value from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")

class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/webhook':
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                post_data = self.rfile.read(content_length)
                event = json.loads(post_data)
                
                event_type = event.get("type", "unknown.event")
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                tx_id = f"STRIPE-{int(datetime.now().timestamp())}"
                
                # Log incoming financial event into SQLite telemetry core
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO telemetry (timestamp, category, tx_id, value, status) VALUES (?, ?, ?, ?, ?)",
                    (timestamp, "Stripe_Webhook", tx_id, 1.00, event_type)
                )
                conn.commit()
                conn.close()
                
                print(f"[WEBHOOK] Captured event: {event_type} at {timestamp}")
                
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Webhook received and logged.")
            except Exception as e:
                print(f"[ERROR] Webhook processing fault: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Internal Server Error")
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(('0.0.0.0', 8000), WebhookHandler)
    print("[MONDAY] Stripe Webhook listener active on port 8000...")
    server.serve_forever()

# 3. Terminate old Python instances and launch background daemons
Write-Host "[MASTER] Terminating existing Python processes..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force

Write-Host "[MASTER] Launching Sovereign Core Daemons..." -ForegroundColor Green
Start-Process -FilePath "python" -ArgumentList "" -WorkingDirectory "" -WindowStyle Hidden
Start-Process -FilePath "python" -ArgumentList "" -WorkingDirectory "" -WindowStyle Hidden

Write-Host "[SUCCESS] Sovereign Core fully deployed, optimized, and revenue daemons running in background." -ForegroundColor Green
