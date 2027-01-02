import requests

def check_wallet_balance(wallet_address):
    print("[M.O.N.D.A.Y.] Initiating Blockchain API Bridge...")
    try:
        url = f"https://blockchain.info/q/addressbalance/{wallet_address}"
        response = requests.get(url)
        
        if response.status_code == 200:
            satoshis = int(response.text)
            btc_balance = satoshis / 100000000
            
            print(f"[+] Target Node: {wallet_address}")
            print(f"[+] Operational Ledger Balance: {btc_balance:,.8f} BTC")
        else:
            print(f"[-] Node rejected query. Status: {response.status_code}")
            
    except Exception as e:
        print(f"[!] Reality stream interrupted. Ledger offline: {e}")

if __name__ == "__main__":
    TARGET_WALLET = "14eF4J5LU3Mgf24J2FyN72dwCfnyHG1WC9"
    check_wallet_balance(TARGET_WALLET)
