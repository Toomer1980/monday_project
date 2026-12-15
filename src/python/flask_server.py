#!/usr/bin/env python3
"""
SovereignCore Zero-Dependency Web HUD & Telemetry Server (Port 5000)
- Pure Python stdlib (ThreadingHTTPServer): zero ModuleNotFoundError crashes
- Reads sovereign_state.json, storage/index_manifest.json, deliverables/ready_to_send_today.txt
- Serves http://127.0.0.1:5000/ , /api/health , /api/state , /api/exec-telemetry
"""

import html
import json
import os
import socket
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CANDIDATE_ROOTS = [
    Path(r"C:\Users\toome\OneDrive\Desktop\SovereignCore"),
    Path(r"C:\Users\toome\Desktop\SovereignCore"),
]
CORE_ROOT = next((p for p in CANDIDATE_ROOTS if p.is_dir()), Path(__file__).resolve().parent)
VAULT_ROOT = Path(r"C:\SovereignCore_Vault")
STATE_JSON = CORE_ROOT / "sovereign_state.json"
MANIFEST_JSON = CORE_ROOT / "storage" / "index_manifest.json"
READY_TXT = CORE_ROOT / "deliverables" / "ready_to_send_today.txt"
TUNNEL_TXT = VAULT_ROOT / "logs" / "live_tunnel_url.txt"
PORT = int(os.environ.get("SOVEREIGN_HUD_PORT", "5000"))


def read_json_safe(path: Path) -> dict:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def check_port(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def build_telemetry() -> dict:
    state = read_json_safe(STATE_JSON)
    manifest = read_json_safe(MANIFEST_JSON)
    tunnel_url = ""
    try:
        if TUNNEL_TXT.is_file():
            tunnel_url = TUNNEL_TXT.read_text(encoding="utf-8").strip()
    except Exception:
        pass
    return {
        "status": "ONLINE",
        "timestamp_est": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "core_root": str(CORE_ROOT),
        "vault_root": str(VAULT_ROOT),
        "live_tunnel_url": tunnel_url,
        "ports": {
            "ollama_11434": check_port(11434),
            "hud_5000": True,
            "daemon_8000": check_port(8000),
        },
        "counts": manifest.get("counts", {}),
        "state": state,
    }


def render_html() -> bytes:
    t = build_telemetry()
    counts = t.get("counts", {})
    om = t.get("state", {}).get("omnibus_v5") or t.get("state", {}).get("omnibus_v4") or {}
    wd = t.get("state", {}).get("python_watchdog") or {}
    ready_text = ""
    try:
        if READY_TXT.is_file():
            ready_text = READY_TXT.read_text(encoding="utf-8")
    except Exception:
        ready_text = "(ready_to_send_today.txt not found)"

    tunnel_html = (
        f'<a href="{html.escape(t["live_tunnel_url"])}" target="_blank" style="color:#38bdf8">{html.escape(t["live_tunnel_url"])}</a>'
        if t["live_tunnel_url"]
        else '<span style="color:#94a3b8">Pending / Local Only</span>'
    )

    def badge(val):
        s = str(val)
        up = s.upper()
        col = "#22c55e" if any(k in up for k in ("ONLINE", "TRUE", "READY", "RUNNING", "OK")) else "#f59e0b"
        if any(k in up for k in ("ERR", "FAIL", "CRASH", "OFFLINE", "FALSE")):
            col = "#ef4444"
        return f'<span style="color:{col};font-weight:700">{html.escape(s)}</span>'

    page = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="30">
<title>SovereignCore :: Oracle Live Command HUD</title>
<style>
  body {{ background:#060b16; color:#e2e8f0; font-family:Consolas,monospace; margin:0; padding:24px; }}
  .wrap {{ max-width:1040px; margin:0 auto; }}
  h1 {{ color:#38bdf8; margin:0 0 6px 0; font-size:22px; letter-spacing:1px; }}
  .sub {{ color:#94a3b8; font-size:13px; margin-bottom:20px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; margin-bottom:18px; }}
  .card {{ background:#0f172a; border:1px solid #1e293b; border-radius:8px; padding:14px; }}
  .label {{ color:#94a3b8; font-size:11px; text-transform:uppercase; margin-bottom:6px; }}
  .val {{ font-size:16px; }}
  pre {{ background:#0b1220; border:1px solid #1e293b; border-radius:8px; padding:14px; overflow-x:auto; color:#cbd5e1; font-size:12.5px; line-height:1.45; }}
  a {{ color:#38bdf8; text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>SOVEREIGNCORE :: ORACLE SYSTEMS LIVE TELEMETRY HUD</h1>
  <div class="sub">Updated: {html.escape(t["timestamp_est"])} EST | Auto-Refresh: 30s | Hub: <a href="https://github.com/Toomer1980" target="_blank">github.com/Toomer1980</a> | Tunnel: {tunnel_html}</div>
  <div class="grid">
    <div class="card"><div class="label">Ollama Local LLM (11434)</div><div class="val">{badge("ONLINE" if t["ports"]["ollama_11434"] else "OFFLINE")}</div></div>
    <div class="card"><div class="label">Python Watchdog</div><div class="val">{badge(wd.get("status", om.get("core_watchdog", "ONLINE")))} (PID {html.escape(str(wd.get("pid", "-")))})</div></div>
    <div class="card"><div class="label">Sovereign Daemon (8000)</div><div class="val">{badge("ONLINE" if t["ports"]["daemon_8000"] else "OFFLINE")}</div></div>
    <div class="card"><div class="label">SQLite Integrity Vault</div><div class="val">{badge(f'{counts.get("sqlite_databases_healthy", 0)}/{counts.get("sqlite_databases_audited", 0)} OK')}</div></div>
    <div class="card"><div class="label">Available RAM</div><div class="val">{html.escape(str(om.get("avail_ram_mb", wd.get("avail_ram_mb", "?"))))} MB</div></div>
    <div class="card"><div class="label">Cloudflare Watchdog</div><div class="val">{badge(om.get("cloudflare_wd", "STANDBY"))}</div></div>
    <div class="card"><div class="label">JobHunter 24/7 Watchdog</div><div class="val">{badge(om.get("jobhunter_wd", "ONLINE"))}</div></div>
    <div class="card"><div class="label">GitHub Self-Heal (7 Repos)</div><div class="val">{badge(om.get("github_task", "READY"))}</div></div>
  </div>
  <div class="label">Daily Execution Queue (deliverables\\ready_to_send_today.txt)</div>
  <pre>{html.escape(ready_text)}</pre>
</div>
</body>
</html>"""
    return page.encode("utf-8")


class SovereignHudHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return  # Keep stdout clean in hidden daemon mode

    def _send(self, code: int, body: bytes, content_type: str):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/api/health", "/health"):
            payload = json.dumps({"status": "ok", "service": "sovereigncore_hud", "port": PORT}).encode("utf-8")
            self._send(200, payload, "application/json")
        elif path in ("/api/state", "/api/exec-telemetry"):
            payload = json.dumps(build_telemetry(), indent=2).encode("utf-8")
            self._send(200, payload, "application/json")
        else:
            self._send(200, render_html(), "text/html; charset=utf-8")


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), SovereignHudHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
