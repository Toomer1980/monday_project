import sys
import state_manager

def transmit_command():
    if len(sys.argv) < 2:
        print("[!] Usage: python uplink.py \"Your command here\"")
        return
        
    command_text = " ".join(sys.argv[1:])
    state = state_manager.load_state()
    
    if "system" not in state:
        state["system"] = {}
        
    state["system"]["pending_command"] = command_text
    state_manager.save_state(state)
    print(f"[+] Operational Directive transmitted to SovereignCore: '{command_text}'")

if __name__ == '__main__':
    transmit_command()
