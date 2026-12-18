import time
import ccxt
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

console = Console()
exchange = ccxt.kraken()

def generate_dashboard():
    table = Table(title="Monday System Status - Crypto Feed", expand=True)
    table.add_column("Asset", style="cyan", no_wrap=True)
    table.add_column("Price (USD)", style="green")
    table.add_column("Status", style="bold magenta")

    try:
        btc_ticker = exchange.fetch_ticker('BTC/USD')
        eth_ticker = exchange.fetch_ticker('ETH/USD')
        
        table.add_row("BTC/USD", f"${btc_ticker['last']:,.2f}", "ONLINE")
        table.add_row("ETH/USD", f"${eth_ticker['last']:,.2f}", "ONLINE")
    except Exception as e:
        table.add_row("Feed Error", str(e), "DEGRADED")

    return Panel(table, title="[bold blue]SovereignCore Control Terminal[/bold blue]", border_style="bright_blue")

if __name__ == "__main__":
    console.print("[bold green]Starting Monday UI Test... Press CTRL+C to stop.[/bold green]\n")
    try:
        with Live(generate_dashboard(), refresh_per_second=0.5, console=console) as live:
            while True:
                time.sleep(3)
                live.update(generate_dashboard())
    except KeyboardInterrupt:
        console.print("\n[bold yellow]UI Test stopped.[/bold yellow]")
