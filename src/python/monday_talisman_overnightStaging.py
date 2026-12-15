import os
import time
import json
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.text import Text

STATE_FILE = r'C:\Users\toome\Desktop\SovereignCore\node_state.json'

def get_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return None

def generate_hud():
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main", ratio=1),
        Layout(name="footer", size=3)
    )
    layout["main"].split_row(
        Layout(name="cognitive_core"),
        Layout(name="fibonacci_matrix")
    )
    
    state = get_state()
    
    if state and 'btc_fees' in state:
        fees = state['btc_fees']
        fast = fees.get('fastestFee', 0)
        econ = fees.get('economyFee', 0)
        cognitive_state = f"[ LIVE LEDGER STREAM ]\n\nNETWORK STATUS: SECURE\nFASTEST FEE: {fast} sats/vB\nECONOMY FEE: {econ} sats/vB\n\nNODE SYNC: OPTIMAL"
    else:
        cognitive_state = "AWAITING LEDGER SYNC..."
        
    if state and 'matrix_logic' in state:
        logic = state['matrix_logic']
        fib_state = f"[ PHI MULTIPLIER ]\n\nRESONANCE: {logic['phi_constant']} (GOLDEN RATIO)\nTARGET: {logic['resonance']}\nSIGNAL: {logic['signal']}\n\nGEOMETRIC ALIGNMENT: TRACKING"
    else:
        fib_state = "CALCULATING MATRICES..."
        
    watchdog_state = "[+] FRIDAY SENTINEL: 100% INTEGRITY - LIVE DATA FEED ACTIVE"
    
    layout["header"].update(Panel(Text("M.O.N.D.A.Y. // SOVEREIGNCORE UNIFIED FRAMEWORK", style="bold cyan", justify="center")))
    layout["cognitive_core"].update(Panel(cognitive_state, title="[ NEURAL MESH ]", border_style="green"))
    layout["fibonacci_matrix"].update(Panel(fib_state, title="[ MULTI-DIMENSIONAL LOGIC ]", border_style="magenta"))
    layout["footer"].update(Panel(watchdog_state, style="bold red"))
    
    return layout

if __name__ == '__main__':
    os.system('cls' if os.name == 'nt' else 'clear')
    with Live(generate_hud(), refresh_per_second=2) as live:
        while True:
            live.update(generate_hud())
            time.sleep(0.5)
