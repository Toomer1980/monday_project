import asyncio
import json
import os
import subprocess
import threading
import time
import psutil
import ccxt.async_support as ccxt
from flask import Flask
from flask_socketio import SocketIO
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.layout import Layout

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sovereign_core_secret'
socketio = SocketIO(app, cors_allowed_origins="*")

system_data = {
    "crypto": {},
    "telematics": {}
}

def get_termux_battery():
    try:
        res = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=2)
        if res.returncode == 0:
            data = json.loads(res.stdout)
            percentage = data.get("percentage", "N/A")
            status = data.get("status", "DISCHARGING")
            temp = data.get("temperature", None)
            temp_str = f" ({temp:.1f}°C)" if isinstance(temp, (int, float)) else ""
            return f"{percentage}% [{status}]{temp_str}"
    except Exception:
        pass
    return "N/A (Grant API Permission)"

def update_telematics():
    # CPU Usage
    try:
        cpu_val = psutil.cpu_percent(interval=None)
        cpu_str = f"{cpu_val}%"
    except Exception:
        cpu_str = "Restricted"

    # RAM Usage
    try:
        ram = psutil.virtual_memory()
        ram_str = f"{ram.percent}% ({ram.used // (1024**2)}MB / {ram.total // (1024**2)}MB)"
    except Exception:
        ram_str = "Restricted"

    # Termux Home Storage
    try:
        termux_home = os.path.expanduser("~")
        disk = psutil.disk_usage(termux_home)
        disk_str = f"{disk.percent}% ({disk.free // (1024**3)}GB free)"
    except Exception:
        disk_str = "Restricted"

    # Termux Hardware Battery API
    battery_str = get_termux_battery()

    system_data["telematics"] = {
        "cpu": cpu_str,
        "ram": ram_str,
        "disk": disk_str,
        "battery": battery_str
    }
    socketio.emit("telematics_update", system_data["telematics"])

async def fetch_crypto_loop():
    exchange = ccxt.kraken()
    try:
        while True:
            try:
                btc = await exchange.fetch_ticker('BTC/USD')
                eth = await exchange.fetch_ticker('ETH/USD')
                system_data["crypto"] = {
                    "BTC/USD": f"${btc['last']:,.2f}",
                    "ETH/USD": f"${eth['last']:,.2f}",
                    "status": "ONLINE"
                }
                socketio.emit("crypto_update", system_data["crypto"])
            except Exception as e:
                system_data["crypto"]["status"] = f"ERROR: {str(e)[:15]}"
            await asyncio.sleep(2)
    finally:
        await exchange.close()

def start_async_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_until_complete(fetch_crypto_loop())

def make_layout():
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main", ratio=1)
    )
    layout["main"].split_row(
        Layout(name="crypto", ratio=1),
        Layout(name="telematics", ratio=1)
    )

    layout["header"].update(
        Panel("[bold blue]SOVEREIGN CORE - MONDAY ENGINE[/bold blue] | [green]SocketIO: http://localhost:5000[/green]", border_style="blue")
    )

    crypto_table = Table(title="Async Crypto Feed", expand=True)
    crypto_table.add_column("Asset", style="cyan")
    crypto_table.add_column("Price", style="green")
    crypto_table.add_column("Status", style="magenta")

    crypto_info = system_data.get("crypto", {})
    status = crypto_info.get("status", "INITIALIZING")
    crypto_table.add_row("BTC/USD", crypto_info.get("BTC/USD", "Fetching..."), status)
    crypto_table.add_row("ETH/USD", crypto_info.get("ETH/USD", "Fetching..."), status)

    layout["crypto"].update(Panel(crypto_table, border_style="cyan"))

    telem_table = Table(title="Device Telematics", expand=True)
    telem_table.add_column("Metric", style="yellow")
    telem_table.add_column("Value", style="bold white")

    telem_info = system_data.get("telematics", {})
    telem_table.add_row("CPU Load", telem_info.get("cpu", "N/A"))
    telem_table.add_row("RAM Usage", telem_info.get("ram", "N/A"))
    telem_table.add_row("Disk Usage", telem_info.get("disk", "N/A"))
    telem_table.add_row("Battery", telem_info.get("battery", "N/A"))

    layout["telematics"].update(Panel(telem_table, border_style="yellow"))

    return layout

def run_socketio():
    socketio.run(app, host="0.0.0.0", port=5000, log_output=False, allow_unsafe_werkzeug=True)

if __name__ == "__main__":
    console = Console()

    socket_thread = threading.Thread(target=run_socketio, daemon=True)
    socket_thread.start()

    async_loop = asyncio.new_event_loop()
    async_thread = threading.Thread(target=start_async_loop, args=(async_loop,), daemon=True)
    async_thread.start()

    try:
        with Live(make_layout(), refresh_per_second=2, console=console) as live:
            while True:
                update_telematics()
                live.update(make_layout())
                time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[bold yellow]SovereignCore Engine stopped.[/bold yellow]")
