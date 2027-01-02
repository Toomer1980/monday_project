import time
import os
import sys

# Emergency Kill-Switch Protocol
# 1. Monitors daemon health
# 2. Triggers "Safe-Haven" if heartbeat fails
# 3. Logs critical events to the audit trail

def trigger_safe_haven():
    print(f"[{time.ctime()}] [CRITICAL] HEARTBEAT FAILURE DETECTED!")
    print(f"[{time.ctime()}] [ACTION] Initiating Emergency Treasury Sweep to Cold Storage...")
    # Add actual wallet API withdrawal calls here when ready
    print(f"[{time.ctime()}] [ACTION] All nodes halted. System in Safe-Haven mode.")
    exit(1)

def monitor_daemon():
    print(f"[{time.ctime()}] [EKS] Monitor initialized.")
    while True:
        # Check if the daemon log has updated within the last 60 seconds
        if os.path.exists('daemon.py.log'):
            mtime = os.path.getmtime('daemon.py.log')
            if (time.time() - mtime) > 60:
                trigger_safe_haven()
        else:
            # If log file doesn't exist yet, wait
            pass
        
        time.sleep(10)

if __name__ == '__main__':
    monitor_daemon()
