import os
import re
from datetime import datetime

LOG_PATH = r"C:\Users\toome\Desktop\SovereignCore\local_pulse.log"
VOLATILITY_ALERT_THRESHOLD = 15.00  # Trigger notice if variance exceeds $15.00 between 30s checks

def parse_price(log_line):
    # Regex extract price pattern from hybrid or unified log strings
    match = re.search(r"Spot:\s*\$(\d+\.\d+)|at\s*\$(\d+\.\d+)", log_line)
    if match:
        return float(match.group(1) or match.group(2))
    return None

def inspect_latest_pulse():
    print("\n[M.O.N.D.A.Y. Advanced Analytics Workspace]")
    if not os.path.exists(LOG_PATH):
        print("[-] No autonomous telemetry found. Loop is idling.")
        return

    try:
        with open(LOG_PATH, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]

        total_records = len(lines)
        print(f"[+] Total Historical Pulse Records: {total_records}")
        
        # Pull last 5 logs for timeline evaluation
        recent_entries = lines[-5:]
        print("\n--- Recent Internal Timeline ---")
        for entry in recent_entries:
            print(f" > {entry}")

        # Compute immediate variance window if we have at least 2 entries
        if total_records >= 2:
            p1 = parse_price(lines[-2])
            p2 = parse_price(lines[-1])
            
            if p1 and p2:
                delta = abs(p2 - p1)
                direction = "▲ Spreading" if p2 > p1 else "▼ Compressing"
                print("\n--- Real-Time Variance Delta ---")
                print(f" Previous Tick: ${p1:.3f} | Current Tick: ${p2:.3f}")
                print(f" Delta Shift: ${delta:.3f} ({direction})")
                
                if delta >= VOLATILITY_ALERT_THRESHOLD:
                    print(f" [ALERT] Volatility Threshold Exceeded! Delta >= ${VOLATILITY_ALERT_THRESHOLD:.2f}")
                else:
                    print(f" [Nominal] Structural entropy within bounds.")
            else:
                print("\n[-] Active metrics missing pricing metadata. Skipping variance calculation.")
                
    except Exception as e:
        print(f"[-] Error calculating pulse metrics: {e}")

if __name__ == '__main__':
    inspect_latest_pulse()