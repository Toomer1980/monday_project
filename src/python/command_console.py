import time, os

# This acts as your direct interface to the Swarm
def watch_for_commands():
    print("[!] C2 INTERFACE ONLINE. AWAITING INPUT...")
    while True:
        if os.path.exists('control_signal.txt'):
            with open('control_signal.txt', 'r') as f:
                cmd = f.read().strip()
                if cmd:
                    print(f"[!] BROADCASTING COMMAND: {cmd}")
                    # In a production environment, this triggers a socket broadcast
                    # For now, we update the global state
                    with open('current_strategy.txt', 'w') as f2:
                        f2.write(cmd)
                    os.remove('control_signal.txt')
        time.sleep(1)

if __name__ == '__main__':
    watch_for_commands()
