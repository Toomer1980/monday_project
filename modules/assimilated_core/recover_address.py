try:
    import vault_manager
    # Attempt to access common attribute names for the address
    for attr in ['active_address', 'address', 'wallet_pubkey', 'current_swarm_node']:
        if hasattr(vault_manager, attr):
            print(f"FOUND ADDRESS IN {attr}: {getattr(vault_manager, attr)}")
except Exception as e:
    print(f"Error accessing vault_manager: {e}")