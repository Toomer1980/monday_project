from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os

class NotificationHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/notify':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data)
            
            title = data.get("title", "M.O.N.D.A.Y.")
            message = data.get("message", "System ping received.")
            
            # Execute Termux API command to show Android notification
            os.system(f'termux-notification -t "{title}" -c "{message}"')
            
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Notification triggered successfully")

if __name__ == "__main__":
    server = HTTPServer(('0.0.0.0', 8080), NotificationHandler)
    print("[MONDAY] Android local listener active on port 8080...")
    server.serve_forever()
