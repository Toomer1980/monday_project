import time
import os
import json
from datetime import datetime

WORKSPACE = r"C:\Users\toome\Desktop\SovereignCore"

def listen_events():
    print("[*] EventListener online and monitoring bus.")
    while True:
        time.sleep(10)

if __name__ == "__main__":
    listen_events()
