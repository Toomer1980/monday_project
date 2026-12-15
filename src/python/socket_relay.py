import socket
import sys

HOST = '0.0.0.0'  # Listen on all interfaces for Termux connection
PORT = 8888

def start_relay():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"[SOCKET RELAY] Listening on port {PORT} for Android Termux sync...")
    
    try:
        while True:
            conn, addr = server.accept()
            print(f"[CONNECTED] Sync request from Termux client at {addr}")
            data = conn.recv(1024).decode('utf-8')
            if data:
                print(f"[RECEIVED] Payload: {data}")
                response = f"SovereignCore Sync ACK: Received '{data}'"
                conn.sendall(response.encode('utf-8'))
            conn.close()
    except KeyboardInterrupt:
        print("\n[RELAY] Socket relay shutting down.")
        server.close()

if __name__ == "__main__":
    start_relay()
