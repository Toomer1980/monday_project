import http.server
import socketserver
import os

PORT = 8080
DIRECTORY = r'C:\Users\toome\Desktop\SovereignCore'

class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.path = '/audit_report.txt'
        return http.server.SimpleHTTPRequestHandler.do_GET(self)

os.chdir(DIRECTORY)
with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"Serving SovereignCore Dashboard at http://localhost:{PORT}")
    httpd.serve_forever()
