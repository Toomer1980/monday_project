import os
import json
import re
import subprocess
import sys
from datetime import datetime

CORE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
MANIFEST_PATH = os.path.join(CORE_DIR, "core_manifest.json")
PULSE_PATH = os.path.join(CORE_DIR, "sys_pulse.json")

def get_system_pulse():
    """Reads the shared pulse file to grab real-time runtime metrics."""
    if not os.path.exists(PULSE_PATH):
        return "STATUS: IDLE | Standby Mode"
    try:
        with open(PULSE_PATH, "r", encoding='utf-8') as f:
            pulse = json.load(f)
        
        last_seen = datetime.fromisoformat(pulse.get("last_cycle", ""))
        next_wake = datetime.fromisoformat(pulse.get("next_wake", ""))
        status = pulse.get("status", "ACTIVE")
        
        now = datetime.now()
        if now < next_wake:
            time_left = next_wake - now
            mins_left = int(time_left.total_seconds() / 60)
            return f"STATUS: {status} | Last Cycle: {last_seen.strftime('%H:%M:%S')} | Next Wake in: {mins_left}m"
        else:
            return f"STATUS: {status} | Wake cycle imminent or pending run."
    except Exception:
        return "STATUS: UNKNOWN | Parsing Telemetry Error"

def generate_core_manifest():
    """Scans the directory structure cleanly and writes the cache."""
    print(f"\n[...] Scanning {CORE_DIR} (~34k+ files)... Please wait...")
    start_time = datetime.now()
    
    manifest = {
        "generated_at": start_time.isoformat(),
        "root": CORE_DIR,
        "files": []
    }
    
    exclude_dirs = {'.git', 'venv', '__pycache__', '.pytest_cache'}
    
    for root, dirs, files in os.walk(CORE_DIR):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        for file in files:
            if file in ("core_manifest.json", "sys_pulse.json"):
                continue
            full_path = os.path.join(root, file)
            try:
                stat = os.stat(full_path)
                relative_path = os.path.relpath(full_path, CORE_DIR)
                manifest["files"].append({
                    "name": file,
                    "relative_path": relative_path,
                    "size_bytes": stat.st_size,
                    "last_modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })
            except Exception:
                continue
                
    with open(MANIFEST_PATH, "w", encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
        
    duration = (datetime.now() - start_time).total_seconds()
    print(f"[✓] Registry synced successfully in {duration:.2f} seconds.")
    input("\nPress Enter to return to HUD...")

def query_and_execute_files():
    """Queries the manifest and triggers detached background execution."""
    if not os.path.exists(MANIFEST_PATH):
        print("[!] No manifest found to search. Please run a re-index first.")
        input("\nPress Enter to return...")
        return

    with open(MANIFEST_PATH, "r", encoding='utf-8') as f:
        data = json.load(f)

    search_term = input("\nEnter search keyword or pattern: ").strip()
    if not search_term:
        return

    print(f"\n--- Search Results for '{search_term}' ---")
    matches = []
    
    try:
        pattern = re.compile(search_term, re.IGNORECASE)
        for file_info in data["files"]:
            if pattern.search(file_info["relative_path"]):
                matches.append(file_info)
    except Exception as e:
        print(f"[!] Invalid search pattern: {e}")
        input("\nPress Enter to return...")
        return

    if not matches:
        print(" No matching paths located in the core registry.")
        input("\nPress Enter to return to HUD...")
        return

    for i, match in enumerate(matches[:20], 1):
        size_kb = match['size_bytes'] / 1024
        print(f" [{i}] {match['relative_path']} ({size_kb:.1f} KB)")
    
    if len(matches) > 20:
        print(f"\n... and {len(matches) - 20} more matches. Narrow search if needed.")

    choice = input("\nTo run a script, enter its index number (or Press Enter to skip): ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < min(len(matches), 20):
            target_script = os.path.join(CORE_DIR, matches[idx]['relative_path'])
            
            if target_script.endswith('.py'):
                print(f"\n[!] Spawning DETACHED background process for: {matches[idx]['name']}")
                try:
                    CREATE_NEW_CONSOLE = 0x00000010
                    subprocess.Popen([sys.executable, target_script], creationflags=CREATE_NEW_CONSOLE)
                    print("[✓] Process detached successfully. Main HUD interface remains open.")
                except Exception as e:
                    print(f"[!] Failed to detach process: {e}")
            else:
                print("[!] Only Python (.py) module execution is handled directly currently.")
        else:
            print("[!] Selection out of range.")
            
    input("\nPress Enter to return to HUD...")

def run_context_llm():
    """Launches the context injector directly from the HUD interface."""
    injector_path = os.path.join(CORE_DIR, "context_injector.py")
    if not os.path.exists(injector_path):
        print("[!] context_injector.py missing from core directory.")
        input("\nPress Enter to return...")
        return
    
    user_prompt = input("\nEnter prompt for local model (or press Enter to run baseline update check): ").strip()
    if not user_prompt:
        user_prompt = "Summarize our current local infrastructure state based on config files."

    print(f"\n[!] Initializing Context Engine thread...")
    try:
        # Runs synchronously inside the HUD so you can view the response directly on screen
        subprocess.run([sys.executable, injector_path], input=user_prompt, text=True)
    except Exception as e:
        print(f"[!] Failed to run context engine: {e}")
    input("\nPress Enter to return to HUD...")

def display_analysis_ui():
    """Main terminal runtime interface loop."""
    while True:
        if not os.path.exists(MANIFEST_PATH) or os.path.getsize(MANIFEST_PATH) == 0:
            generate_core_manifest()
            
        try:
            with open(MANIFEST_PATH, "r", encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError:
            print("[!] Cached manifest corrupted.")
            generate_core_manifest()
            continue

        os.system('cls' if os.name == 'nt' else 'clear')
        print("=" * 60)
        print(f" SOVEREIGN CORE HUD | Active Registry Engine ")
        print(f" Telemetry | {get_system_pulse()}")
        print(f" Last Full Index Sync: {data['generated_at']}")
        print("=" * 60)
        
        categories = {
            "Python Engine Scripts (.py)": 0,
            "Configuration/Data (.json, .yaml, .txt)": 0,
            "Automation Pipelines (.bat, .ps1)": 0,
            "Other Assets/Modules": 0
        }
        
        for file_info in data["files"]:
            name = file_info["name"].lower()
            if name.endswith(".py"):
                categories["Python Engine Scripts (.py)"] += 1
            elif name.endswith((".json", ".yaml", ".txt")):
                categories["Configuration/Data (.json, .yaml, .txt)"] += 1
            elif name.endswith((".bat", ".ps1")):
                categories["Automation Pipelines (.bat, .ps1)"] += 1
            else:
                categories["Other Assets/Modules"] += 1

        for category, count in categories.items():
            print(f"  » {category.ljust(40)} : {count:,}")
        print("-" * 60)
        print(f"  TOTAL MANAGED ECOSYSTEM FILES : {len(data['files']):,}")
        print("=" * 60)
        print("\n[1] Search & Execute Detached Modules")
        print("[2] Force Re-index System State")
        print("[3] Query Core LLM (Context Injected)")
        print("[4] Exit Core HUD")
        
        choice = input("\nSelect execution thread (#): ").strip()
        if choice == "1":
            query_and_execute_files()
        elif choice == "2":
            generate_core_manifest()
        elif choice == "3":
            run_context_llm()
        elif choice == "4":
            print("[...] Disengaging interface. Core remains active.")
            break

if __name__ == "__main__":
    display_analysis_ui()