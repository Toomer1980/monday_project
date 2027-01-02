from bitcoinlib.wallets import Wallet
import sys

# REPLACE THE LINE BELOW WITH YOUR SEED
MNEMONIC = "ocean know wreck settle enroll member axis cancel primary ripple else royal" 

PATHS = ["m/44'/0'/0'", "m/49'/0'/0'", "m/84'/0'/0'", "m/88'/0'/0'"]

def scan():
    for path in PATHS:
        try:
            print(f"Scanning path: {path}")
            w = Wallet.create(f"Rec_{path.replace('/', '_')}", keys=MNEMONIC, scheme='bip32', key_path=path)
            w.scan()
            bal = w.balance()
            if bal > 0:
                print(f"!!! FOUND BALANCE at {path}: {bal} satoshis")
        except Exception as e:
            print(f"Error at {path}: {e}")

if __name__ == '__main__':
    scan()
