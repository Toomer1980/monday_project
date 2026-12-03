import concurrent.futures
import subprocess

MODULES = [
    ["python", "wallet_agent.py"],
    ["python", "valuation.py"],
    ["python", "monday_bridge.py"],
    ["python", "hud.py"]
]

def launch_module(cmd):
    try:
        # Allowing standard I/O routing lets the HUD take over the visual terminal output cleanly
        process = subprocess.Popen(cmd)
        process.wait()
    except Exception as e:
        pass

def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(MODULES)) as executor:
        futures = [executor.submit(launch_module, mod) for mod in MODULES]
        concurrent.futures.wait(futures)

if __name__ == '__main__':
    main()
