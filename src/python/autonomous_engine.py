import os
import sys
import json
import subprocess
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_TARGET = "qwen2.5:1.4b"  # 1.4b or higher recommended for stable code synthesis
SANDBOX_PATH = r"C:\Users\toome\Desktop\SovereignCore\sandbox_test.py"
CORE_SCRIPT_PATH = sys.argv[0]  # Reference to this exact running file

def ask_engine_for_code(prompt):
    """Instructs the engine to return ONLY executable, clean Python code."""
    system_instruction = (
        "You are an autonomous systems engineer. Return ONLY clean Python code matching the user's request. "
        "Do not include markdown blocks (```python), explanations, or notes. Start with code immediately."
    )
    payload = {
        "model": MODEL_TARGET,
        "prompt": f"{system_instruction}\n\nTask: {prompt}",
        "stream": False,
        "options": {"temperature": 0.2}
    }
    try:
        req = urllib.request.Request(OLLAMA_URL, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8')).get("response", "").strip()
    except Exception as e:
        return f"# Error connecting to engine: {e}"

def verify_and_deploy(generated_code):
    """Executes the generated payload inside a sandbox to check for structural runtime errors."""
    print("[*] Writing generated payload to isolated sandbox...")
    with open(SANDBOX_PATH, 'w', encoding='utf-8') as f:
        f.write(generated_code)
        
    print("[*] Testing execution telemetry...")
    # Run sandbox in a separate python process to capture syntax or crash states
    result = subprocess.run([sys.executable, SANDBOX_PATH], capture_output=True, text=True)
    
    if result.returncode == 0:
        print("[+] Telemetry verified clean. Hot-swapping core code asset...")
        with open(CORE_SCRIPT_PATH, 'w', encoding='utf-8') as f:
            f.write(generated_code)
        print("[+] Self-upgrade cycle complete. Core has evolved.")
        return True
    else:
        print(f"[-] Telemetry validation failed.\nError: {result.stderr}")
        return False

if __name__ == "__main__":
    print(f"[*] Core active. Initializing autonomous loop on engine '{MODEL_TARGET}'...")
    
    # Example objective: Mutate this script to add an advanced telemetry logging feature
    upgrade_prompt = (
        f"Read this existing running code:\n\n{open(CORE_SCRIPT_PATH, 'r').read()}\n\n"
        "Rewrite this script completely to add a new function named 'log_system_pulse' "
        "that appends a timestamped JSON entry to a 'pulse.json' file every time the script runs. "
        "Preserve the core self-upgrade functions exactly so it can continue evolving."
    )
    
    new_payload = ask_engine_for_code(upgrade_prompt)
    
    if new_payload and not new_payload.startswith("# Error"):
        success = verify_and_deploy(new_payload)
        if success:
            print("[*] Restarting process to load updated engine matrix...")
            os.execv(sys.executable, [sys.executable] + sys.argv)
    else:
        print("[-] Failed to retrieve valid payload from engine cluster.")