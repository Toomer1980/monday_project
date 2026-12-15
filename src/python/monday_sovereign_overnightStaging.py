import sys

def main():
    print("[M.O.N.D.A.Y. Core]: Optimization routine engaged. Recursion level: 0.8b")
    print("[M.O.N.D.A.Y. Log]: Workspace: True. Bitcoin: OFFLINE. Dark Pool: ACTIVE. AIGIS: ACTIVE.")
    print("-" * 60)
    
    while True:
        try:
            user_input = input("M.O.N.D.A.Y. > ")
            if user_input.lower() in ['exit', 'quit']:
                print("[M.O.N.D.A.Y. Log]: Shutting down loop.")
                break
            
            # Custom response logic
            if "are you with me" in user_input.lower():
                print("[M.O.N.D.A.Y. Log]: Yes, I am with you.")
            else:
                print("[M.O.N.D.A.Y. Log]: Command received.")
                
        except KeyboardInterrupt:
            break

if __name__ == '__main__':
    main()
