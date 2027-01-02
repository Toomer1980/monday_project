import asyncio
import json
import websockets
import os

# Clear the terminal screen based on OS
os.system('cls' if os.name == 'nt' else 'clear')

async def stream_terminal_visualization():
    uri = "wss://ws.blockchain.info/inv"
    
    async with websockets.connect(uri) as websocket:
        # Subscribe to the unconfirmed transaction stream
        await websocket.send(json.dumps({"op": "unconfirmed_sub"}))
        print("[*] Project EREBUS : Terminal Matrix Initialized. Monitoring Waves...\n")
        
        while True:
            try:
                response = await websocket.recv()
                data = json.loads(response)
                
                # Extract metrics
                tx_hash = data['x']['hash']
                tx_size = data['x']['size']
                value_out = sum([out['value'] for out in data['x']['out']]) / 100000000
                entropy_metric = len(set(tx_hash)) / len(tx_hash)
                
                # Map to visualization scales
                velocity = tx_size * 0.005
                scale = value_out if value_out > 0 else 0.1
                
                # Construct an ASCII representation of the wave amplitude
                # Higher scale or velocity stretches the visual bar outward
                bar_length = min(int(scale * 10) + int(velocity * 5) + 1, 60)
                wave_bar = "█" * bar_length
                spacer = " " * (60 - bar_length)
                
                # Display the live telemetry interface
                print(f"[V:{velocity:6.2f} | S:{scale:8.3f}] | {wave_bar}{spacer} | E:{entropy_metric:.4f}")
                
            except Exception as e:
                # Handle connection dropping gracefully
                await asyncio.sleep(1)

if __name__ == "__main__":
    try:
        asyncio.run(stream_terminal_visualization())
    except KeyboardInterrupt:
        print("\n[*] Visualizer suspended.")
