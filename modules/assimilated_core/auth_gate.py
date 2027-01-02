import hashlib
import getpass

def verify_admin_access():
    # Production Hash
    stored_credential_hash = '5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8'
    
    print("=========================================================")
    print("            SOVEREIGNCORE LOCAL SECURITY GATE            ")
    print("=========================================================")
    user_input = getpass.getpass("Enter Admin Passphrase to unlock execution: ")
    
    input_hash = hashlib.sha256(user_input.encode()).hexdigest()
    
    if input_hash == stored_credential_hash:
        print("[+] Access Granted.")
        return True
    else:
        print("[-] Access Denied.")
        return False

if __name__ == '__main__':
    verify_admin_access()
