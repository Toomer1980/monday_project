import time
import json
import os

STATE_FILE = r'C:\Users\toome\Desktop\SovereignCore\node_state.json'
PHI = 1.618

def evaluate_matrix():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                state = json.load(f)
            
            if 'btc_fees' in state:
                fast = state['btc_fees'].get('fastestFee', 0)
                if fast > 0:
                    resonance = round(fast * PHI, 2)
                    signal = "HIGH_RESONANCE" if fast > 30 else "STABILIZED"
                    
                    state['matrix_logic'] = {
                        'resonance': resonance,
                        'signal': signal,
                        'phi_constant': PHI
                    }
                    
                    with open(STATE_FILE, 'w') as f:
                        json.dump(state, f)
        except Exception as e:
            pass

if __name__ == '__main__':
    while True:
        evaluate_matrix()
        time.sleep(5)
