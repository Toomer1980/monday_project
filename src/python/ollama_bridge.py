import ollama
import json
import os
import time

def analyze_and_respond():
    base_dir = r"C:\Users\toome\OracleSystems"
    while True:
        state_file = os.path.join(base_dir, "sovereign_state.json")
        if os.path.exists(state_file):
            with open(state_file, 'r') as f:
                context = json.load(f)
            prompt = f"Analyze this ledger state and provide a strategic adjustment for the darkpool portfolio: {context}"
            try:
                response = ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])
                print(f"[OLLAMA ANALYSIS]: {response['message']['content']}")
            except Exception as e:
                print(f"[-] Ollama Engine Offline: {e}")
        time.sleep(60)

if __name__ == '__main__':
    analyze_and_respond()
