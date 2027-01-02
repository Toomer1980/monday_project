import base64

def encrypt_payload(data: str) -> str:
    return base64.b64encode(data.encode('utf-8')).decode('utf-8')

def decrypt_payload(encoded_data: str) -> str:
    return base64.b64decode(encoded_data.encode('utf-8')).decode('utf-8')

if __name__ == '__main__':
    secret = "SovereignCore_Master_Access_2026"
    encrypted = encrypt_payload(secret)
    print(f"[M.O.N.D.A.Y. Vault] Encrypted: {encrypted}")
    print(f"[M.O.N.D.A.Y. Vault] Decrypted: {decrypt_payload(encrypted)}")