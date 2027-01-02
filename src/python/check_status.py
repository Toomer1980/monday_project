import psutil
import sqlite3
from pathlib import Path

DB_FILE = Path(r"C:\sovereign_core\ledger\core.db")

def check_system():
    print("=================================================================")
    print("              M.O.N.D.A.Y. CORE SYSTEM INTEGRITY               ")
    print("=================================================================")
    
    # Check processes
    running_procs = []
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = " ".join(proc.info['cmdline']) if proc.info['cmdline'] else ""
            if "python" in proc.info['name'].lower():
                if "stripe_webhook_server.py" in cmdline:
                    running_procs.append("Stripe Webhook Server (ONLINE)")
                elif "alert_daemon.py" in cmdline:
                    running_procs.append("Alert Daemon (ONLINE)")
                elif "orchestrator.py" in cmdline:
                    running_procs.append("Sovereign Orchestrator (ONLINE)")
                elif "sovereign_hud.py" in cmdline:
                    running_procs.append("HUD Display (ONLINE)")
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    print(" Active Background Daemons:")
    if running_procs:
        for p in running_procs:
            print(f"   -> {p}")
    else:
        print("   -> [WARNING] No core Python daemons detected.")
        
    print("-----------------------------------------------------------------")
    print(" Latest Ledger Telemetry Snapshot:")
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT timestamp, category, value, status FROM telemetry ORDER BY id DESC LIMIT 5")
        rows = cursor.fetchall()
        conn.close()
        for r in rows:
            print(f"   [{r[0]}] {r[1]:<22} | Val: {r[2]:<10.2f} | {r[3]}")
    except Exception as e:
        print(f"   -> [ERROR] Could not read ledger database: {e}")
        
    print("=================================================================")

if __name__ == "__main__":
    check_system()
