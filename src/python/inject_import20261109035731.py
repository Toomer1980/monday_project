import sys
import state_manager

def inject_command(command_text):
    state = state_manager.load_state()
    # Add a new 'command_queue' to our state
    if 'command_queue' not in state:
        state['command_queue'] = []
    
    state['command_queue'].append(command_text)
    state_manager.save_state(state)
    print(f"Command injected: '{command_text}'")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = " ".join(sys.argv[1:])
        inject_command(cmd)
    else:
        print("Usage: python inject.py 'your command here'")