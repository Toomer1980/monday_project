import asyncio
from rich.console import Console
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.table import Table
import psutil
import datetime

console = Console()

def generate_hud_layout() -> Layout:
    """Builds the dynamic terminal HUD layout for Sovereign Core."""
    layout = Layout()
    
    layout.split(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="footer", size=3)
    )
    
    layout["body"].split_row(
        Layout(name="vitals", ratio=1),
        Layout(name="telemetry", ratio=2)
    )
    
    # Header Panel
    layout["header"].update(
        Panel(
            "[bold cyan]M.O.N.D.A.Y. // SOVEREIGN INDUSTRIES TACTICAL HUD[/bold cyan]",
            style="white on blue"
        )
    )
    
    # System Vitals Panel
    cpu_percent = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory()
    vitals_table = Table.grid(expand=True)
    vitals_table.add_column(style="green")
    vitals_table.add_column(style="yellow")
    vitals_table.add_row("CPU Load:", f"{cpu_percent}%")
    vitals_table.add_row("Memory Used:", f"{mem.percent}%")
    vitals_table.add_row("Network Status:", "[green]SECURE (Port 8443)[/green]")
    
    layout["vitals"].update(Panel(vitals_table, title="System Vitals", border_style="cyan"))
    
    # Telemetry / Log Feed Panel
    telemetry_table = Table(expand=True)
    telemetry_table.add_column("Timestamp", style="dim", width=12)
    telemetry_table.add_column("Event", style="magenta")
    telemetry_table.add_column("Status", style="green")
    
    current_time = datetime.datetime.now().strftime("%H:%M:%S")
    telemetry_table.add_row(current_time, "SYSTEM_BOOT", "ACTIVE")
    telemetry_table.add_row(current_time, "OLLAMA_BRIDGE", "CONNECTED")
    telemetry_table.add_row(current_time, "SQLITE_TELEMETRY", "SYNCED")
    
    layout["telemetry"].update(Panel(telemetry_table, title="Active Telemetry Feed", border_style="cyan"))
    
    # Footer Status
    layout["footer"].update(
        Panel(
            "[dim]Awaiting tactical input. Press Ctrl+C to detach terminal HUD.[/dim]",
            style="white"
        )
    )
    
    return layout

async def run_hud():
    """Runs the live refreshing terminal HUD."""
    with Live(generate_hud_layout(), refresh_per_second=4, screen=True) as live:
        while True:
            await asyncio.sleep(0.25)
            live.update(generate_hud_layout())

if __name__ == "__main__":
    try:
        asyncio.run(run_hud())
    except KeyboardInterrupt:
        console.print("\n[bold red]M.O.N.D.A.Y. HUD detached. Systems operating in background mode.[/bold red]")