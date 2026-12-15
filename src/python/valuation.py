import time
import json
import urllib.request
import state_manager

def live_market_feed():
    print("[*] Valuation Node: Live market telemetry initialized.")
    
    # Establishing baseline structural holdings for Monday to run yield strategies against
    base_btc = 2.45
    base_eth = 18.0
    base_sol = 150.0

    while True:
        try:
            # Fetching live 2026 data from public REST endpoints
            url = 'https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana&vs_currencies=usd'
            req = urllib.request.Request(url, headers={'User-Agent': 'SovereignCore/1.0'})
            
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())

            btc = data.get('bitcoin', {}).get('usd', 0)
            eth = data.get('ethereum', {}).get('usd', 0)
            sol = data.get('solana', {}).get('usd', 0)

            total_val = (btc * base_btc) + (eth * base_eth) + (sol * base_sol)

            metrics = {
                'status': 'LIVE_SYNC_ACTIVE',
                'btc_ticker': f'\',
                'eth_ticker': f'\',
                'sol_ticker': f'\',
                'gross_asset_value': f'\'
            }
        except Exception as e:
            metrics = {'status': 'API_RATE_LIMITED', 'fallback_mode': 'ENGAGED'}

        state_manager.update_agent_status('Valuation', metrics)
        # 45-second delay to respect standard public API rate limits
        time.sleep(45) 

if __name__ == '__main__':
    live_market_feed()
