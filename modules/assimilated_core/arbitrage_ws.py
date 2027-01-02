import asyncio
import json
import websockets
import sys
import time

async def stream_kraken(symbol):
    uri = "wss://ws.kraken.com"
    ws_symbol = symbol.replace("/", "/")
    while True:
        try:
            async with websockets.connect(uri) as websocket:
                await websocket.send(json.dumps({
                    "event": "subscribe",
                    "pair": [ws_symbol],
                    "subscription": {"name": "ticker"}
                }))
                async for message in websocket:
                    data = json.loads(message)
                    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], dict):
                        yield 'kraken', float(data[1]['b'][0]), float(data[1]['a'][0])
        except Exception:
            await asyncio.sleep(2)

async def run_hud(symbol):
    print(f"\033[2J\033[H[*] Launching WebSocket Real-Time Stream for {symbol}...")
    async for exchange, bid, ask in stream_kraken(symbol):
        print(f"\r\033[K[WS HUD] {exchange.upper()} | {symbol} | Bid: {bid} | Ask: {ask} | Time: {time.strftime('%H:%M:%S')}", end="")

if __name__ == "__main__":
    sym = sys.argv[1] if len(sys.argv) > 1 else 'ADA/USD'
    asyncio.run(run_hud(sym))
