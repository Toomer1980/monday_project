from bitcoinlib.wallets import Wallet
import logging

def broadcast_sweep(source_addr, dest_addr):
    try:
        # Load your vault to sign transactions
        w = Wallet('SovereignVault')
        logging.info(f"AUTHORIZING SWEEP: {source_addr} -> {dest_addr}")
        
        # Initiate the transaction using the vault's authority
        tx = w.send_to(dest_addr, amount='all', fee='normal')
        
        logging.info(f"TRANSACTION BROADCAST SUCCESS: {tx.txid}")
        return True
    except Exception as e:
        logging.error(f"BROADCAST_CRITICAL_FAILURE: {e}")
        return False
