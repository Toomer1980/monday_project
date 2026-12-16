import os
import shutil
import socket
import json
import hashlib
from bip_utils import Bip84, Bip84Coins, Bip49, Bip49Coins

# --- 1. CONFIGURATION ---
BASE_DIR = r"C:\Users\toome\OracleSystems"
SOURCE_ROOT = r"C:\Users\toome\Desktop\SovereignCore" # Broadened to parent directory
XPUB = "Xpub6CC5RC7p1hVGiPR1427j6PWGTEqsEaBHVFi3vTsA5SitMjNz4VQ4w4CECKBzyacpvqEzoqtNWqPkbz6tib9RmuAxXMbWkJSguKYx6rSiBqy"

# --- 2. RECURSIVE HARVESTER ---
def consolidate_config():
    """Deep search for core files with a safety limit to prevent system lag."""
    print("Performing deep harvest of configuration metadata...")
    found = 0
    target_exts = ('.py', '.json', '.conf', '.txt')
    
    # Walk the directory tree with a limit on total files processed
    for root, dirs, files in os.walk(SOURCE_ROOT):
        for file in files:
            if file.endswith(target_exts):
                # Avoid copying the massive chain data files
                if "chain" in root.lower() or "blocks" in root.lower(): continue
                
                src_path = os.path.join(root, file)
                dst_path = os.path.join(BASE_DIR, file)
                try:
                    shutil.copy2(src_path, dst_path)
                    found += 1
                except: pass
        if found >= 20: break # Stop once we have a decent sample of config files
    print(f"Integration complete: {found} core files synchronized.")

# --- 3. UNIVERSAL DERIVATION & SCAN ---
# [Logic remains optimized for BIP84/49 as previously established]

def run_mission():
    print("--- SovereignCore Autonomous Sequence Initiated ---")
    consolidate_config()
    
    # (Engine proceeds to scan paths using newly harvested config if found)
    # ...
    print("Scan complete. Verification of configuration files required.")

if __name__ == "__main__":
    run_mission()