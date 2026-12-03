import time
import json
import urllib.request
import os

STATE_FILE = r'C:\Users\toome\Desktop\SovereignCore\node_state.json'

def poll_network():
    try:
        req = urllib.request.Request('https://mempool.space/api/v1/fees/recommended', headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                
                state = {}
                if os.path.exists(STATE_FILE):
                    try:
                        with open(STATE_FILE, 'r') as f:
                            state = json.load(f)
                    except:
                        pass
                
                state['btc_fees'] = data
                state['timestamp'] = time.time()
                
                with open(STATE_FILE, 'w') as f:
                    json.dump(state, f)
    except Exception as e:
        pass

if __name__ == '__main__':
    while True:
        poll_network()
        time.sleep(15) # Poll every 15 seconds
