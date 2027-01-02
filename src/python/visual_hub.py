import asyncio
import json
import websockets
import os
import sys
import urllib.request
import gc  # Force memory garbage collection

# Pointing to our newly compiled, parameter-baked engine
MODEL_NAME = "monday-core"
OLLAMA_API_URL = "http://localhost:11434/api/generate"
LOG_FILE_PATH = "erebus_audit_log.txt"

def log_forensic_output(telemetry, output_text):
    """Writes every core execution to a permanent text log on your disk."""
    with open(LOG_FILE_PATH, "a", encoding="utf-8") as f:
        f.write("="*90 + "\n")
        f.write(f"[ANOMALY LOG TIME-STAMPED]\n")
        f.write(f"Telemetry Ingested: {telemetry}\n")
        f.write(f"M.O.N.D.A.Y. Output:\n{output_text}\n")
        f.write("="*90 + "\n\n")

def prompt_monday_core(payload_string):
    """Routes data directly to the new monday-core model layer."""
    # Note: System prompt is now baked inside the model, so we send a clean payload
    payload = {
        "model": MODEL_NAME,
        "prompt": f"[LOGISTIC TELEMETRY STREAM]: {payload_string}",
        "stream": False
    }
    try:
        req = urllib.request.Request(
            OLLAMA_API_URL,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            core_response = res_data.get('response', '[-] Execution state returned empty.')
            
            # Write to permanent disk log
            log_forensic_output(payload_string, core_response)
            return core_response
    except Exception as e:
        return f"[-] Failed to sync with monday-core model architecture: {e}"
    finally:
        # Explicitly release references and flush memory buffers to prevent RAM buildup
        gc.collect()

async def live_hud_orchestrator():
    uri = "wss://ws.blockchain.info/inv"
    
    os.system('cls' if os.name == 'nt' else 'clear')
    print("="*90)
    print(" [M.O.N.D.A.Y. UNIFIED CORES ACTIVE] -> OPERATING ON CUSTOM MODELFILE ARCHITECTURE")
    print(f" Target Model: [{MODEL_NAME}] // Logging State: [ACTIVE -> {LOG_FILE_PATH}]")
    print("="*90 + "\n")

    async with websockets.connect(uri) as websocket:
        await websocket.send(json.dumps({"op": "unconfirmed_sub"}))
        
        while True:
            try:
                message = await websocket.recv()
                data = json.loads(message)
                
                tx_hash = data['x']['hash']
                tx_size = data['x']['size']
                value_out = sum([out['value'] for out in data['x']['out']]) / 100000000
                entropy = len(set(tx_hash)) / len(tx_hash)
                
                velocity = tx_size * 0.005
                scale = value_out if value_out > 0 else 0.1
                
                bar_length = min(int(scale * 8) + int(velocity * 4) + 1, 35)
                hud_wave = "█" * bar_length + "░" * (35 - bar_length)
                
                sys.stdout.write(f"\r[HUD] [Vel: {velocity:5.2f} | Scale: {scale:7.2f}] |{hud_wave}| Entropy: {entropy:.4f}")
                sys.stdout.flush()
                
                # Real-Time Anomaly Routing Rule
                if scale > 75.0 or velocity > 20.0:
                    print(f"\n\n[CRITICAL LOGISTIC SURGE] -> Out of Bounds Threshold Detected.")
                    alert_packet = f"Data surge anomaly. Scale={scale:.2f}, Velocity={velocity:.2f}, Entropy={entropy:.4f}."
                    
                    print("Routing to Compiled M.O.N.D.A.Y. Core...")
                    response = prompt_monday_core(alert_packet)
                    print(f"\n[M.O.N.D.A.Y. CORE OUTPUT]\n{response}\n")
                    print("="*90 + "\n")
                    
            except KeyboardInterrupt:
                print("\n\n[*] System environment suspended cleanly.")
                break
            except Exception:
                await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(live_hud_orchestrator())