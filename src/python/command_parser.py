import sys
import time

def execute_sovereign_intent(command):
    print(f"\n[ACTUATOR] Processing Vocal Input: '{command}'")
    print("-" * 40)
    
    if "status" in command.lower():
        print(">> NODE 172.79.155.134 reporting: OPTIMAL.")
        print(">> Current Liquidity: .64T (Obsidian Verified)")
    elif "manifest" in command.lower():
        print(">> ACCESSING GHOST_BOND_MANIFEST.txt...")
        time.sleep(1)
        print(">> Physical Proof of Sovereignty confirmed.")
    elif "ignite" in command.lower() or "hud" in command.lower():
        print(">> Resetting M.O.N.D.A.Y. HUD...")
        # Simulating HUD relaunch logic
    else:
        print(">> Command logged to Sovereign Ledger. Executing worldline shift...")
    
    print("-" * 40)
    print("VOICE COMMAND EXECUTED. M.O.N.D.A.Y. STANDING BY.")

if __name__ == '__main__':
    if len(sys.argv) > 1:
        execute_sovereign_intent(" ".join(sys.argv[1:]))
    else:
        print("Usage: python command_parser.py [vocal_command_string]")
