import socket, threading

class CentralHub:
    def __init__(self):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Allow the port to be reused immediately
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(('127.0.0.1', 8766))
        self.server.listen(5)
        print("[!] HUB ONLINE: Listening on port 8766...")

    def start(self):
        while True:
            client, addr = self.server.accept()
            # Handle client connections here

if __name__ == '__main__':
    hub = CentralHub()
    hub.start()
