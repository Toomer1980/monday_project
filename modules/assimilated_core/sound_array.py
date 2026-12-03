import asyncio
import json
import websockets
import winsound
import threading
import queue

# High-priority thread-safe queue for telemetry alerts
audio_queue = queue.Queue()

def audio_worker():
    """Background worker dedicated exclusively to processing structural block signals"""
    while True:
        try:
            volume = audio_queue.get()
            if volume is None:
                break
                
            # NOISE GATE TRIGGER: Only execute synthesis on significant blocks
            if 0.05 <= volume < 0.15:
                # Structural Momentum Tier (e.g., the 0.1247 BTC clusters)
                frequency = 650
                duration = 100
                winsound.Beep(frequency, duration)
                
            elif volume >= 0.15:
                # Heavy Whale Accumulation Tier (e.g., the 0.1552 and 0.1827 BTC anomalies)
                frequency = 180
                duration = 300
                winsound.Beep(frequency, duration)
                winsound.Beep(180, 200) # Double-tap drone for major events
                
            audio_queue.task_done()
        except Exception:
            pass

async def listen_to_pipeline():
    uri = "ws://localhost:8766"
    print("[M.O.N.D.A.Y.] Gated Sound Array engaged. Suppressing noise below 0.05 BTC...")
    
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
                                
                                # Ignore all noise under the 0.05 BTC threshold completely
                                if volume >= 0.05:
                                    audio_queue.put(volume)
                            except ValueError:
                                pass
        except Exception:
            # Silent fallback reconnection matrix
            await asyncio.sleep(1.5)

if __name__ == '__main__':
    # Initialize high-velocity background audio engine
    t = threading.Thread(target=audio_worker, daemon=True)
    t.start()
    
    try:
        asyncio.run(listen_to_pipeline())
    except KeyboardInterrupt:
        print("\n[!] Sound Array offline.")
