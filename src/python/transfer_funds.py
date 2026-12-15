import os
from bitcoinlib.wallets import Wallet

# Configuration
WALLET_NAME = "Pirates Booty "
DESTINATION = "16ciUj1j6KzSQqXGYsGxtYFCmWHKDghqWa"

def initiate_secure_transfer(amount_btc):
    try:
        w = Wallet(WALLET_NAME)
        w.scan()
        t = w.send_to(DESTINATION, amount_btc, fee='normal')
        print(f"[M.O.N.D.A.Y.] Transaction staged: {t.txid}")
        return t
    except Exception as e:
        print(f"[!] Transfer halted: {e}")

if __name__ == '__main__':
    print("[M.O.N.D.A.Y.] Ready to initiate transfer. Verify destination address before proceed.")
