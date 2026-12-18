import socket, time

def connect_to_hub():
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    while True:
        try:
            client.connect(('127.0.0.1', 8766))
            print("[+] Connected to Swarm Hub.")
            return client
        except:
            print("[!] Hub offline, retrying...")
            time.sleep(2)
