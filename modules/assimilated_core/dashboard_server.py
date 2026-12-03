from http.server import SimpleHTTPRequestHandler, HTTPServer
import json
import os

PORT = 8080

class DashboardHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            
            # Local HTML Dashboard Interface
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>SovereignCore Local Dashboard</title>
                <style>
                    body { font-family: monospace; background-color: #121212; color: #00FF00; padding: 20px; }
                    .container { max-width: 800px; margin: 0 auto; border: 1px solid #00FF00; padding: 20px; }
                    h1 { border-bottom: 1px solid #00FF00; pb: 10px; }
                    .status-item { margin: 10px 0; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>SOVEREIGNCORE LOCAL HUD</h1>
                    <div class="status-item"><strong>Core Engine Status:</strong> ACTIVE (Local Loop)</div>
                    <div class="status-item"><strong>Environment:</strong> Local Desktop Development</div>
                    <div class="status-item"><strong>Network Binding:</strong> 127.0.0.1:8080</div>
                </div>
            </body>
            </html>
            """
            self.wfile.write(bytes(html, "utf8"))
        else:
            self.send_error(404, "File Not Found")

def run():
    server_address = ('127.0.0.1', PORT)
    httpd = HTTPServer(server_address, DashboardHandler)
    print(f"[+] Local Dashboard live at http://127.0.0.1:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[-] Server shutting down.")
        httpd.server_close()

if __name__ == '__main__':
    run()
