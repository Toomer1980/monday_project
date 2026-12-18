import asyncio
import websockets
import json
import os

async def real_world_stream():
    local_uri = "ws://localhost:8766"
    coinbase_uri = "wss://ws-feed.exchange.coinbase.com"
    
    print("[M.O.N.D.A.Y.] Divination Core Online. Linking directly to US reality state...")
    
    while True:
        try:
            async with websockets.connect(local_uri) as local_ws:
                print("[+] Local HUD Pipeline connected.")
                
                async with websockets.connect(coinbase_uri) as coinbase_ws:
                    print("[+] US Global Ledger Connection Established (Coinbase Feed).")
                    
                    subscribe_msg = {
                        "type": "subscribe",
                        "product_ids": ["BTC-USD"],
                        "channels": ["ticker"]
                    }
                    await coinbase_ws.send(json.dumps(subscribe_msg))
                    
                    while True:
                        message = await coinbase_ws.recv()
                        trade_data = json.loads(message)
                        
                        if trade_data.get('type') == 'ticker':
                            price = float(trade_data.get('price', 0))
                            qty = float(trade_data.get('last_size', 0))
                            trade_id = trade_data.get('trade_id', 'LIVE_TICK')
                            
                            payload = {
                                'source': 'BTC_MANIFEST',
                                'value': f"[LIVE_TRADE] ID: {trade_id} | PRICE: ${price:,.2f} | VOL: {qty:.4f} BTC"
                            }
                            
                            await local_ws.send(json.dumps(payload))
                            
        except Exception as e:
            print(f"[!] Reality stream interrupted. Reconnecting... ({e})")
            await asyncio.sleep(2)

if __name__ == '__main__':
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(real_world_stream())
