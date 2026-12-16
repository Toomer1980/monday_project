import os
import time
import sqlite3
import requests
from datetime import datetime

# ==========================================
# SYSTEM CONFIGURATION
# ==========================================
DB_PATH = r"C:\Users\toome\OracleSystems\storage\global_memory.db"
XPUB_STRING = "xpub6CC5RC7p1hVGiPR1427j6PWGTEqsEaBHVFi3vTsA5SitMjNz4VQ4w4CECKBzyacpvqEzoqtNWqPkbz6tib9RmuAxXMbWkJSguKYx6rSiBqy"
FETCH_INTERVAL = 60  # Check every 60 seconds

# WEBHOOK TELEMETRY (Optional)
# If you want Discord or Slack alerts on your Android HUD, add your webhook URL here.
WEBHOOK_URL = "" 

# ==========================================
# DATA ROUTING & VOLATILITY LAYER
# ==========================================
def log_to_database(log_class, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class TEXT, subj TEXT, timestamp TEXT, message TEXT
            )
        """)
        cursor.execute("""
            INSERT INTO system_logs (class, subj, timestamp, message)
            VALUES (?, 'XPUB_DAEMON', ?, ?)
        """, (log_class, timestamp, message))
        conn.commit()
    except Exception as e:
        print(f"[{timestamp}] [CRITICAL] Internal DB Logging Failure: {e}")
    finally:
        if 'conn' in locals(): conn.close()

def get_last_known_tx_count():
    """
    Queries the database to inspect the previous cycle's transaction tally.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Find the most recent successful Activity_Log entry for this daemon
        cursor.execute("""
            SELECT message FROM system_logs 
            WHERE subj = 'XPUB_DAEMON' AND class = 'Activity_Log'
            ORDER BY id DESC LIMIT 1
        """)
        row = cursor.fetchone()
        if row:
            # Parse out the count from the message format: "...Total TX Count: X"
            parts = row[0].split("Total TX Count: ")
            if len(parts) > 1:
                return int(parts[1].strip())
    except Exception as e:
        print(f"[WARN] Failed to parse historical ledger baseline metrics: {e}")
    finally:
        if 'conn' in locals(): conn.close()
    return None

def trigger_alert(message):
    """
    Broadcasts state mutations upstream to the HUD framework or remote channels.
    """
    print(f"\n[ALERT TRIGGERED] {message}\n")
    if WEBHOOK_URL:
        try:
            requests.post(WEBHOOK_URL, json={"content": f"⚠️ **SovereignCore Alert:** {message}"}, timeout=5)
        except Exception as e:
            print(f"[ERROR] Telemetry broadcast packet drop: {e}")

# ==========================================
# ENGINE CORE LOOP
# ==========================================
def fetch_blockchain_info_xpub(xpub):
    endpoint = f"https://blockchain.info/rawaddr/{xpub}?limit=5"
    try:
        response = requests.get(endpoint, timeout=15)
        if response.status_code == 200:
            return response.json(), None
        else:
            return None, f"HTTP Error Status: {response.status_code}"
    except requests.exceptions.RequestException as e:
        return None, f"Network Connection Intercept Loss: {str(e)}"

def main():
    print("====================================================")
    print("SovereignCore Active Delta Monitor Active...")
    print("State Monitoring Mode: Persistent Comparison Vector")
    print("====================================================")
    
    log_to_database("System_Log", "Active Delta Engine tracking initialization matrix complete.")

    while True:
        # Establish prior baseline stats before analyzing new data packet
        last_tx_count = get_last_known_tx_count()
        
        data, error = fetch_blockchain_info_xpub(XPUB_STRING)
        if error:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] [ERROR] {error}")
            log_to_database("Error_Log", error)
        else:
            final_balance = data.get("final_balance", 0) / 100000000.0
            tx_count = data.get("n_tx", 0)
            
            # Print localized status update
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Syncing: Balance={final_balance:.8f} BTC | TXs={tx_count}")
            
            # Evaluate Volatility Metrics
            if last_tx_count is not None and tx_count > last_tx_count:
                delta = tx_count - last_tx_count
                alert_msg = f"On-chain modification detected for xpub. New Transactions confirmed: +{delta}. Current Total: {tx_count}. Updated Balance: {final_balance:.8f} BTC"
                trigger_alert(alert_msg)
                log_to_database("Volatility_Alert", alert_msg)
            
            # Commit the baseline to history
            summary_msg = f"Wallet Synced. Balance: {final_balance:.8f} BTC | Total TX Count: {tx_count}"
            log_to_database("Activity_Log", summary_msg)
            
        time.sleep(FETCH_INTERVAL)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[INFO] Daemon loop safely parked via console interrupt.")