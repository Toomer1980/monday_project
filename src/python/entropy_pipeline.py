import asyncio
import json
import websockets
import datetime

async def stream_and_record_entropy():
    uri = "wss://ws.blockchain.info/inv"
    log_file_path = "entropy_matrix_log.jsonl"
    
    async with websockets.connect(uri) as websocket:
        subscribe_message = json.dumps({"op": "unconfirmed_sub"})
        await websocket.send(subscribe_message)
        print(f"[*] Pipeline Active. Recording data matrix to {log_file_path}...")
        
        while True:
            try:
                response = await websocket.recv()
                data = json.loads(response)
                
                tx_hash = data['x']['hash']
                tx_size = data['x']['size']
                value_out = sum([out['value'] for out in data['x']['out']]) / 100000000
                entropy_metric = len(set(tx_hash)) / len(tx_hash)
                
                # Structured data payload with a live UTC timestamp anchor
                render_inputs = {
                    "timestamp": datetime.datetime.utcnow().isoformat(),
                    "vortex_velocity": round(tx_size * 0.005, 4),
                    "chromatic_shift": round(entropy_metric * 1.5, 4),
                    "fractal_scale": round(value_out if value_out > 0 else 0.1, 4)
                }
                
                # Format as a single-line string
                matrix_string = json.dumps(render_inputs)
                print(f"[DATA MATRIX] {matrix_string}")
                
                # Append directly to the local storage index file
                with open(log_file_path, "a") as file:
                    file.write(matrix_string + "\n")
                    
            except Exception as e:
                print(f"[-] Data gap encountered: {e}")
                await asyncio.sleep(2)

if __name__ == "__main__":
    try:
        asyncio.run(stream_and_record_entropy())
    except KeyboardInterrupt:
        print("\n[*] Storage pipeline closed cleanly.")