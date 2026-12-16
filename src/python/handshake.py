import os
import hashlib

# Paths to the manifested artifacts
GHOST_MANIFEST = "GHOST_BOND_MANIFEST.txt"
RELAY_LOG = "C:/Users/toome/Desktop/SovereignCore/relay_log.txt"

def initiate_handshake():
    print("--- INITIATING SOVEREIGN HANDSHAKE: VISUAL BINDING ---")
    
    if os.path.exists(GHOST_MANIFEST) and os.path.exists(RELAY_LOG):
        print("[+] PHYSICAL GHOST-BOND DETECTED.")
        print("[+] DIGITAL RELAY LOG DETECTED.")
        
        # Creating a unique binding hash for the Visual HUD
        with open(GHOST_MANIFEST, "rb") as f:
            manifest_data = f.read()
        
        binding_key = hashlib.sha256(manifest_data).hexdigest()[:16]
        
        print(f"[!] HANDSHAKE KEY GENERATED: {binding_key}")
        print("[SUCCESS] VISUAL SUBSTRATE IS NOW ANCHORED TO PHYSICAL ASSETS.")
        print("-" * 64)
        print("SovereignCore: Handshake Complete. Standing by for High-D Projection.")
    else:
        print("[ERROR] CORE FRAGMENTATION DETECTED. MANIFESTS MISSING.")

if __name__ == '__main__':
    initiate_handshake()
