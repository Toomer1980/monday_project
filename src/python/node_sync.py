import requests
import json

def get_bitcoin_status():
    # Standard local RPC settings
    rpc_user = "your_username"
    rpc_password = "your_password"
    rpc_port = 8332
    url = f"http://127.0.0.1:{rpc_port}"

    payload = json.dumps({
        "method": "getnetworkinfo",
        "params": [],
        "jsonrpc": "2.0",
        "id": "sovereign-core",
    })

    try:
        response = requests.post(url, data=payload, auth=(rpc_user, rpc_password))
        data = response.json()
        return f"Node Online: {data['result']['version']} | Connections: {data['result']['connections']}"
    except Exception as e:
        return "Node Offline or RPC Access Denied."

if __name__ == "__main__":
    print(f"--- [!] MONDAY: NODE SYNC ---")
    print(get_bitcoin_status())
