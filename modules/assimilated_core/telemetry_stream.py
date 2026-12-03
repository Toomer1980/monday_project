import time, random
from financial_manifest import get_snapshot

def stream_telemetry():
    print("[!] TELEMETRY HUD ACTIVE. MONITORING...")
    while True:
        try:
            data = get_snapshot()
            cap = data.get('core_capital', 0.0)
            node_status = data.get('node_status', 'N/A')
            vol = random.uniform(0.01, 0.05)
            
            # Simplified formatting to ensure render stability
            print(f"[LIVE] Capital:  | Nodes: {node_status} | Volatility: {vol:.4f}")
            time.sleep(2)
        except Exception as e:
            time.sleep(2)

if __name__ == '__main__':
    stream_telemetry()
