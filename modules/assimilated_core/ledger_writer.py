import time
import json
import os
import csv

STATE_FILE = r'C:\Users\toome\Desktop\SovereignCore\node_state.json'
LEDGER_FILE = r'C:\Users\toome\Desktop\SovereignCore\resonance_ledger.csv'
LAST_LOGGED = 0

def write_ledger():
    global LAST_LOGGED
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                state = json.load(f)
            
            if 'matrix_logic' in state and 'btc_fees' in state:
                current_time = state.get('timestamp', 0)
                
                # Only log new, unique states that trigger the Phi threshold
                if current_time > LAST_LOGGED and state['matrix_logic'].get('signal') == 'HIGH_RESONANCE':
                    file_exists = os.path.isfile(LEDGER_FILE)
                    
                    with open(LEDGER_FILE, 'a', newline='') as f_out:
                        writer = csv.writer(f_out)
                        if not file_exists:
                            writer.writerow(['Timestamp_Local', 'Fastest_Fee_sats_vB', 'Phi_Resonance_Target', 'Signal_Status'])
                        
                        formatted_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(current_time))
                        writer.writerow([
                            formatted_time,
                            state['btc_fees'].get('fastestFee'),
                            state['matrix_logic'].get('resonance'),
                            state['matrix_logic'].get('signal')
                        ])
                    
                    LAST_LOGGED = current_time
        except Exception as e:
            pass # Failsafe against write collisions

if __name__ == '__main__':
    while True:
        write_ledger()
        time.sleep(10) # Sweep the state file every 10 seconds
