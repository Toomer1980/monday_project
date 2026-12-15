import json
import logging
import os
import psutil
from flask import Flask, jsonify, request
from flask_socketio import SocketIO

app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24).hex()
socketio = SocketIO(app, cors_allowed_origins="*")

logging.basicConfig(
    filename=os.path.join(os.path.dirname(__file__), '..', 'logs', 'monday.log'),
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "online",
        "system": "M.O.N.D.A.Y.",
        "cpu_usage_pct": psutil.cpu_percent(interval=None),
        "ram_usage_pct": psutil.virtual_memory().percent
    }), 200

@app.route('/api/telemetry', methods=['GET'])
def telemetry():
    disk = psutil.disk_usage('/')
    return jsonify({
        "cpu_count": psutil.cpu_count(logical=True),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "ram_used_mb": round(psutil.virtual_memory().used / (1024 * 1024), 2),
        "ram_total_mb": round(psutil.virtual_memory().total / (1024 * 1024), 2),
        "disk_free_gb": round(disk.free / (1024 * 1024 * 1024), 2)
    }), 200

@socketio.on('connect')
def handle_connect():
    logging.info("Client connected to session socket.")

if __name__ == '__main__':
    with open(os.path.join(os.path.dirname(__file__), '..', 'config', 'settings.json')) as f:
        conf = json.load(f)
    print(f"[*] Starting {conf['system_name']} core on {conf['host']}:{conf['port']}...")
    socketio.run(app, host=conf['host'], port=conf['port'], debug=False)
