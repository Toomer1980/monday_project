import asyncio
import websockets
import json
import sqlite3
import os

DB_PATH = r'C:\Users\toome\Desktop\SovereignCore\sovereign_core.db'

def init_database():
    """Initializes the local historical reality ledger table structure"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS market_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_id TEXT,
            source TEXT,
            data_payload TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print("[+] SQLite Reality Ledger Database Initialized.")

def write_to_ledger(trade_id, source, payload):
    """Blocking thread-bound write executed safely inside worker pool"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO market_ledger (trade_id, source, data_payload)
        VALUES (?, ?, ?)
    ''', (trade_id, source, payload))
    conn.commit()
    conn.close()

CONNECTED_CLIENTS = set()

async def handler(websocket):
    CONNECTED_CLIENTS.add(websocket)
    print(f"[+] Client registered on core relay channel.")
    try:
        async for message in websocket:
            data = json.loads(message)
            
            # Asynchronously broadcast out to HUD/listening clusters instantly
            if CONNECTED_CLIENTS:
                await asyncio.gather(*[client.send(json.dumps(data)) for client in CONNECTED_CLIENTS if client != websocket], return_exceptions=True)
            
            # Commit incoming real-world trade payloads to the permanent database
            if data.get('source') == 'BTC_MANIFEST':
                val_str = data.get('value', '')
                
                # Fast string parse to extract individual transaction ID
                trade_id = 'TICK'
                if 'ID: ' in val_str:
                    try:
                        trade_id = val_str.split('ID: ')[1].split(' |')[0]
                    except Exception:
                        pass
                
                # Offload blocking file I/O to a background thread to maintain 0ms latency on HUD
                await asyncio.to_thread(write_to_ledger, trade_id, data.get('source'), val_str)

    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        CONNECTED_CLIENTS.remove(websocket)
        print(f"[-] Client disconnected from core relay channel.")

async def main():
    print("[M.O.N.D.A.Y.] Initializing Persistent Prophet Server Matrix on port 8766...")
    init_database()
    async with websockets.serve(handler, "localhost", 8766):
        await asyncio.Future()

if __name__ == '__main__':
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
