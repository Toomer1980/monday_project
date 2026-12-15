from auth_gate import verify_admin_access
from financial_manifest import get_snapshot

def start_executive_session():
    if verify_admin_access():
        data = get_snapshot()
        print(f"[+] EXECUTIVE SESSION ACTIVE.")
        print(f"[+] Total Core Operational Capital: ${data['core_capital']:,.2f}")
        print(f"[+] Node Status: {data['node_status']}")
    else:
        print("[-] SECURITY BREACH: Access Refused.")

if __name__ == '__main__':
    start_executive_session()
