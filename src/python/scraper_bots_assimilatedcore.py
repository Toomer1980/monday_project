import os
import sys
import stat
import json
import asyncio
import requests
import websockets

TARGET_LOG_PATH = "C:\\Users\\toome\\Desktop\\SovereignCore\\significant_scrapes.json"

def force_write_permission(filepath):
    """Bypasses OS file locks by forcefully removing read-only attributes"""
    try:
        if os.path.exists(filepath):
            current_mode = os.stat(filepath).st_mode
            os.chmod(filepath, current_mode | stat.S_IWRITE)
    except Exception as e:
        print(f"[-] Permission override matrix failed: {e}")

async def run_scraper_cluster():
    uri = "ws://localhost:8766"
    print("[M.O.N.D.A.Y.] Scraper Bots deployed. High-velocity data intercept sequence active.")
    
    while True:
        try:
            async with websockets.connect(uri) as ws:
                while True:
                    msg = await ws.recv()
                    data = json.loads(msg)
                    
                    if data.get('source') == 'BTC_MANIFEST':
                        val = data.get('value', '')
                        if "VOL: " in val:
                            try:
                                vol_str = val.split("VOL: ")[1].split(" ")[0]
                                volume = float(vol_str)
                                
                                # SIGNIFICANT MOVE DETECTED: Trigger local log capture
                                if volume >= 0.05:
                                    print(f"[!] Scraper Bot Intercept: Structural Block Detected -> {val}")
                                    
                                    force_write_permission(TARGET_LOG_PATH)
                                    
                                    log_entries = []
                                    if os.path.exists(TARGET_LOG_PATH):
                                        try:
                                            with open(TARGET_LOG_PATH, 'r') as f:
                                                log_entries = json.load(f)
                                        except:
                                            pass
                                            
                                    log_entries.append({"telemetry": val, "volume": volume})
                                    
                                    with open(TARGET_LOG_PATH, 'w') as f:
                                        json.dump(log_entries, f, indent=4)
                                        
                            except ValueError:
                                pass
        except Exception:
            await asyncio.sleep(1.5)

if __name__ == '__main__':
    try:
        asyncio.run(run_scraper_cluster())
    except KeyboardInterrupt:
        print("\n[!] Scraper cluster recalled.")
