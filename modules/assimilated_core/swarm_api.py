import asyncio
import websockets
import json
import time
import os

LOG_FILE = r'C:\Users\toome\Desktop\SovereignCore\relay_log.txt'

async def send_status_update(ws, status, color):
    """Utility to flash status metrics directly to the HUD cluster"""
    payload = {
        'source': 'SWARM_CONTROL',
        'status': status,
        'color': color
    }
    await ws.send(json.dumps(payload))

async def control_loop():
    uri = "ws://localhost:8766"
    print("[M.O.N.D.A.Y.] Swarm API Node Initialized.")
    
    while True:
        try:
            async with websockets.connect(uri) as websocket:
                print("[+] Swarm connected to port 8766 hub.")
                # Signal the HUD that the Swarm is online and ready
                await websocket.send(json.dumps({'source': 'SWARM_NODE_STATE', 'value': 'ACTIVE // READY', 'color': '#00ffcc'}))
                
                while True:
                    print("\n" + "="*40)
                    print(" SOVEREIGNCORE SWARM CONTROL INTERFACE")
                    print("="*40)
                    print("1. Inject Telemetry Entropy Burst (Test HUD)")
                    print("2. Ping Cluster Nodes")
                    print("3. Exit Control Node")
                    choice = input("Select command sequence: ").strip()
                    
                    if choice == '1':
                        print("[*] Shifting Swarm state to PROCESSING...")
                        await websocket.send(json.dumps({'source': 'SWARM_NODE_STATE', 'value': 'PROCESSING BURST', 'color': '#ffff00'}))
                        
                        print("[*] Generating entropy stream...")
                        # Simulate a direct write to the watched relay log
                        with open(LOG_FILE, 'a') as f:
                            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
                            f.write(f"\n[{timestamp}] [SWARM_BURST] EXECUTING FLOW SIMULATION\n")
                            f.write(f"HEX_STAMP: 0100000001{time.time_ns()}fbd5e980fc02f35c...\n")
                        
                        await asyncio.sleep(1)
                        # Return to ready state
                        await websocket.send(json.dumps({'source': 'SWARM_NODE_STATE', 'value': 'ACTIVE // READY', 'color': '#00ffcc'}))
                        
                    elif choice == '2':
                        print("[*] Pinging cluster matrix...")
                        await websocket.send(json.dumps({'source': 'SWARM_NODE_STATE', 'value': 'PINGING CLUSTER', 'color': '#9933ff'}))
                        await asyncio.sleep(0.5)
                        await websocket.send(json.dumps({'source': 'SWARM_NODE_STATE', 'value': 'ACTIVE // READY', 'color': '#00ffcc'}))
                        
                    elif choice == '3':
                        return
                    else:
                        print("[-] Invalid execution sequence sequence.")
                        
        except Exception as e:
            print(f"[!] Cluster connection lost. Re-establishing link... ({e})")
            await asyncio.sleep(2)

if __name__ == '__main__':
    # Ensure Windows selector event loop is used if applicable
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(control_loop())
