import subprocess
import sys
import time
import os

def start_master():
    print("[*] M.O.N.D.A.Y. Master Controller Engaging...")
    
    # Corrected pathing to target the OracleSystems directory explicitly
    base_dir = r"C:\Users\toome\OracleSystems"
    tracker_path = os.path.join(base_dir, "autonomous_broadcast_tracker.py")
    dashboard_path = os.path.join(base_dir, "dashboard_view.py")
    
    try:
        tracker_proc = subprocess.Popen([sys.executable, tracker_path])
        print(f"[+] Tracker Engine PID: {tracker_proc.pid}")
        
        time.sleep(2)
        
        dashboard_proc = subprocess.Popen([sys.executable, dashboard_path])
        print(f"[+] Dashboard Viewer PID: {dashboard_proc.pid}")
        
        tracker_proc.wait()
        dashboard_proc.wait()
        
    except KeyboardInterrupt:
        print("\n[*] Master Controller shutting down subprocesses...")
        tracker_proc.terminate()
        dashboard_proc.terminate()

if __name__ == '__main__':
    start_master()
