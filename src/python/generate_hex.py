import bitcoin
from bitcoin import *

def create_signed_hex(priv_wif, to_addr, amount_btc):
    print(f"[!] ACCESSING SIGNING GATEWAY...")
    
    # 1. Convert WIF Private Key to Hex
    priv_key_hex = decode_privkey(priv_wif, 'wif')
    
    # 2. Define the Transaction Inputs (UTXO from 15wvV9J...)
    # In a live environment, we'd fetch the specific TXID from the blockchain
    # For this transition, we are structuring the RawTX shell
    tx = mktx("PASTE_TXID_HERE", 0, to_addr, int(amount_btc * 100000000))
    
    # 3. Sign the transaction locally
    signed_tx = sign(tx, 0, priv_key_hex)
    
    print("\n--- SOVEREIGN SIGNED HEX ---")
    print(signed_tx)
    print("----------------------------")
    
    # Automatically move it to the chamber
    with open("C:/Users/toome/Desktop/SovereignCore/signing_chamber.txt", "w") as f:
        f.write(signed_tx)
    print("[SUCCESS] HEX SAVED TO SIGNING_CHAMBER. RELAY DAEMON WILL NOW AUTO-BROADCAST.")

# priv = "YOUR_WIF_PRIVATE_KEY"
# target = "15wvV9JkW13SPSUF3B9pVCCTucCJjS38JY"
# create_signed_hex(priv, target, 10000)
