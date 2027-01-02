import socket
import datetime

# Define the local port number
port = 8332

try:
    # Attempt to connect to the specified port on '127.0.0.1'
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((socket.gethostbyname('127.0.0.1'), port))
except socket.error as e:
    status = "BTC Node Unreachable"
else:
    # If connection succeeds
    status = "BTC Node Listening"

# Append the timestamp and status to a file named 'local_pulse.log'
with open("C:\\Users\\toome\\Desktop\\SovereignCore\\local_pulse.log", "a") as f:
    f.write(f"{datetime.datetime.now()} - {status}\n")