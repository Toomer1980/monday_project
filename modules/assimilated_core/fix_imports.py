import os
import sys

# Add the core directory to sys.path so modules can find each other
fix_code = 'import sys, os; sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))\n'

for file in os.listdir(r'C:\\Users\toome\\Desktop\\SovereignCore\\core'):
    if file.endswith('.py'):
        path = os.path.join(r'C:\\Users\toome\\Desktop\\SovereignCore\\core', file)
        with open(path, 'r') as f:
            lines = f.readlines()
        
        # Inject path fix if not already present
        if 'sys.path.append' not in lines[0]:
            with open(path, 'w') as f:
                f.write(fix_code + "".join(lines))
            print(f'[!] INTEGRITY FIX: {file} updated.')

