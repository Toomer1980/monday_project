import asyncio
import websockets
import json
import logging
import httpx

# Logging for systemic oversight
logging.basicConfig(level=logging.INFO, format='%(asctime)s - - %(message)s')

class SovereignCore:
    def __init__(self, vault_id):
        # Auto-correct capital letters to prevent case-sensitive API errors
        if vault_id.startswith("Xpub"):
            vault_id = "x" + vault_id[1:]
        elif vault_id.startswith("Ypub"):
            vault_id = "y" + vault_id[1:]
        elif vault_id.startswith("Zpub"):
            vault_id = "z" + vault_id[1:]
            
        self.vault = vault_id
        self.balance = 0.0
        self.status = "INITIALIZING"
        self.clients = set()

    async def liquidity_scanner(self):
        """Autonomous Task: Monitor asset health using a native xpub API."""
        async with httpx.AsyncClient() as client:
            while True:
                try:
                    # Querying Blockchain.info balance API which natively aggregates xpub child addresses
                    url = f"https://blockchain.info/balance?active={self.vault}"
                    response = await client.get(url)
                    
                    if response.status_code == 200:
                        data = response.json()
                        vault_data = data.get(self.vault, {})
                        
                        # Convert final_balance from Satoshis to BTC
                        satoshis = vault_data.get("final_balance", 0)
                        self.balance = satoshis / 100_000_000
                        
                        self.status = f"BALANCE: {self.balance:.8f} BTC - PROTECTED"
                        logging.info(self.status)
                        
                        # Trigger emergency broadcast if balance drops below threshold
                        if self.balance < 0.001: 
                            await self.broadcast({"alert": "CRITICAL_ASSET_THRESHOLD"})
                    else:
                        logging.error(f"API Error: Received status code {response.status_code}")
                        
                except Exception as e:
                    logging.error(f"Scanner Error: {e}")
                
                await asyncio.sleep(60) # Scan cycle

    async def broadcast(self, message):
        if self.clients:
            # Concurrent broadcast to all active edge nodes
            await asyncio.gather(*[client.send(json.dumps(message)) for client in self.clients], return_exceptions=True)

    async def handle_node(self, websocket, path):
        self.clients.add(websocket)
        try:
            async for message in websocket:
                data = json.loads(message)
                # Process incoming sensory packages from Android
                if "audio_buffer" in data:
                    logging.info(f"Sensory Ingest: {data['device']} reporting state {data['state']}")
                    await websocket.send(json.dumps({"directive": "CONTINUE_INGEST"}))
        finally:
            self.clients.remove(websocket)

    async def start(self):
        server = await websockets.serve(self.handle_node, "0.0.0.0", 8765)
        logging.info("SovereignCore Engine Online.")
        # Concurrently run both the WebSocket server and the background scanner
        await asyncio.gather(self.liquidity_scanner(), server.wait_closed())

if __name__ == "__main__":
    # Inserted your provided xpub string. Append the final character directly at the end of the string below.
    core = SovereignCore("Xpub6CC5RC7p1hVGiPR1427j6PWGTEqsEaBHVFi3vTsA5SitMjNz4VQ4w4CECKBzyacpvqEzoqtNWqPkbz6tib9RmuAxXMbWkJSguKYx6rSiBqy")
    asyncio.run(core.start())