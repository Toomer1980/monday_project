import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 9999

def trigger_physical_alarm():
    print("[!] Alarm triggered!")
    # Max out the volume channels
    streams = ["alarm", "ring", "music", "notification"]
    for stream in streams:
        subprocess.run(["termux-volume", stream, "15"], stdout=subprocess.DEVNULL)
    
    # Flash light and speak
    subprocess.run(["termux-torch", "on"], stdout=subprocess.DEVNULL)
    for _ in range(3):
        subprocess.run(["termux-vibrate", "-d", "1000"], stdout=subprocess.DEVNULL)
        subprocess.run(["termux-tts-speak", "I am over here!"], stdout=subprocess.DEVNULL)
        time.sleep(1.5)
    subprocess.run(["termux-torch", "off"], stdout=subprocess.DEVNULL)

class BeaconHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/find":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Target acquired.")
            trigger_physical_alarm()

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), BeaconHandler)
    print(f"[*] Phone Beacon Daemon online. Port: {PORT}")
    server.serve_forever()

