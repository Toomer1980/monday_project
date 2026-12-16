import sqlite3

DB_PATH = r"C:\Users\toome\OracleSystems\storage\global_memory.db"

def expand_sovereign_schema():
    """
    Extends the database matrix to support detailed tracking of derived indices.
    """
    print("[+] Connecting to SovereignCore storage vault...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Table 1: Track specific derived addresses and their path locations
    print("[+] Creating address derivation tracking layer...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS derived_addresses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            address TEXT UNIQUE NOT NULL,
            derivation_index INTEGER NOT NULL,
            is_change_address INTEGER DEFAULT 0,
            last_known_balance REAL DEFAULT 0.0,
            tx_count INTEGER DEFAULT 0,
            last_updated TEXT
        )
    """)
    
    # Table 2: Track discrete UTXOs for granular wallet tracking
    print("[+] Creating unspent transaction output ledger...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wallet_utxos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txid TEXT NOT NULL,
            vout INTEGER NOT NULL,
            address TEXT NOT NULL,
            value_sats INTEGER NOT NULL,
            confirmations INTEGER DEFAULT 0,
            UNIQUE(txid, vout)
        )
    """)
    
    conn.commit()
    conn.close()
    print("[SUCCESS] Schema migration complete. Multi-derivation structures online.")

if __name__ == "__main__":
    expand_sovereign_schema()