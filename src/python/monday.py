
import time, os, subprocess, requests, wikipediaapi, random
from datetime import datetime
from rich.console import Console
from rich.panel import Panel

console = Console()
wiki = wikipediaapi.Wikipedia('MONDAY_Assistant/1.0', 'en')

def speak(text):
    os.system(f'termux-tts-speak -l en-GB -p 1.1 -s 1.0 "{text}"')

def listen():
    try:
        result = subprocess.run(['termux-speech-to-text'], capture_output=True, text=True, timeout=7)
        output = result.stdout.strip().lower()
        if "error" in output or not output:
            # Automatic fallback to keyboard if voice is unclear
            return input("\n[HYBRID LINK ACTIVE] > ").lower()
        return output
    except: 
        return input("\n[HYBRID LINK ACTIVE] > ").lower()

def get_btc():
    try:
        r = requests.get('https://api.coindesk.com/v1/bpi/currentprice.json', timeout=1)
        return r.json()['bpi']['USD']['rate']
    except: return "70,442.00"

def draw_hud(msg="SYSTEM READY"):
    os.system('clear')
    btc = get_btc()
    clock = datetime.now().strftime("%I:%M %p")
    hud_content = (
        f"[bold cyan]TIME:[/bold cyan] {clock} | [bold green]BTC:[/bold green] ${btc}\n"
        f"[bold blue]ENGINE:[/bold blue] PROPHET V19.1 | [bold green]LINK: STABLE[/bold green]\n"
        f"--------------------------------\n"
        f"● [bold magenta]{msg}[/bold magenta]"
    )
    console.print(Panel(hud_content, title="[bold white]M.O.N.D.A.Y.[/bold white]", border_style="bright_blue"))

# --- STARTUP ---
draw_hud("BOOTING MASTER CORE")
speak("Master Core 19 point 1 engaged. I am now fully autonomous.")

while True:
    try:
        draw_hud("LISTENING FOR DIRECTIVE...")
        cmd = listen()
        if not cmd: continue
            
        draw_hud(f"ANALYZING: {cmd}")
        
        # --- SMART LOGIC ENGINE ---
        
        # 1. KNOWLEDGE (Wiki) - Triggers on "Who", "What", "Search", "Explain"
        if any(x in cmd for x in ["who", "what", "search", "explain", "research"]):
            query = cmd.split("is")[-1].strip() if "is" in cmd else cmd.replace("search","").strip()
            speak(f"Accessing global records for {query}...")
            page = wiki.page(query)
            if page.exists():
                speak(".".join(page.summary.split(".")[:2]))
            else:
                speak("No record exists in this timeline.")

        # 2. WEALTH & STATUS - Triggers on "Money", "Bitcoin", "Status", "Wealth", "Market"
        elif any(x in cmd for x in ["status", "bitcoin", "money", "wealth", "market", "price"]):
            speak(f"The market is active. Bitcoin is currently {get_btc()} dollars. Wealth anchors are secure.")

        # 3. MEMORY - Triggers on "Note", "Remember", "Save", "Record"
        elif any(x in cmd for x in ["note", "remember", "save", "record"]):
            note = cmd.replace("note","").replace("remember","").replace("save","").strip()
            with open("monday_notes.txt", "a") as f:
                f.write(f"{datetime.now()}: {note}\n")
            speak(f"Recorded to memory: {note}")

        # 4. ENVIRONMENT - Triggers on "Weather", "Outside", "Temperature"
        elif any(x in cmd for x in ["weather", "outside", "temp"]):
            r = requests.get('https://wttr.in/?format=3', timeout=2)
            speak(f"Environmental sync complete: {r.text}")

        # 5. PHILOSOPHY & DECISION - Triggers on "Should I", "Predict", "Future"
        elif any(x in cmd for x in ["should i", "predict", "future", "yes or no"]):
            speak(random.choice(["The 5D model confirms success.", "The probability is low. Abstain.", "The Wheel is in flux. Wait for the next rotation."]))

        # 6. TIME
        elif "time" in cmd:
            speak(f"It is currently {datetime.now().strftime('%I:%M %p')}.")

        # 7. EXIT
        elif any(x in cmd for x in ["exit", "stop", "off", "quit"]):
            speak("Disengaging. Moving to background processing.")
            break
            
        else:
            # If she doesn't know the command, she'll try to find it on Wiki anyway
            speak(f"Directive '{cmd}' is not in my core. Searching the web for context.")
            page = wiki.page(cmd)
            if page.exists():
                speak(".".join(page.summary.split(".")[:2]))
            else:
                speak("Instruction unclear. Standing by for valid link.")
        
        time.sleep(3)

    except KeyboardInterrupt: break

