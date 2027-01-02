import subprocess
import platform
import socket
import datetime
from concurrent.futures import ThreadPoolExecutor
import time

def get_local_subnet():
    """Determines the local machine IP to derive the active subnet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        local_ip = s.getsockname()[0]
    except Exception:
        local_ip = '127.0.0.1'
    finally:
        s.close()
    
    subnet = ".".join(local_ip.split('.')[:-1]) + "."
    return subnet

def ping_host(ip):
    """Pings a single IP address to check if it's active."""
    param = "-n" if platform.system().lower() == "windows" else "-c"
    command = ["ping", param, "1", "-w", "200", ip]
    
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode == 0:
        try:
            hostname = socket.gethostbyaddr(ip)[0]
        except socket.herror:
            hostname = "Unknown_Node"
        return {"ip": ip, "hostname": hostname, "status": "SECURE/ACTIVE"}
    return None

def scan_network():
    subnet = get_local_subnet()
    print(f"[M.O.N.D.A.Y.] Scanning sovereign subnet {subnet}0/24 for unauthorized nodes...")
    
    ips = [f"{subnet}{i}" for i in range(1, 255)]
    active_hosts = []
    
    with ThreadPoolExecutor(max_workers=50) as executor:
        results = executor.map(ping_host, ips)
        for r in results:
            if r:
                active_hosts.append(r)
                print(f"[ALERT] Active Node Detected -> IP: {r['ip']} | Host: {r['hostname']}")
                
    return active_hosts

if __name__ == "__main__":
    while True:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n--- SECURITY SWEEP: {timestamp} ---")
        scan_network()
        # Scan interval set to 60 seconds
        time.sleep(60)