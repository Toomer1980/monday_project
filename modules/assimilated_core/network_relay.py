import socket

def check_local_port(port=11434):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    if result == 0:
        print(f"[M.O.N.D.A.Y. Gateway] Port {port} ACTIVE.")
    else:
        print(f"[M.O.N.D.A.Y. Gateway] Port {port} INACTIVE / RESERVED.")

if __name__ == '__main__':
    check_local_port()