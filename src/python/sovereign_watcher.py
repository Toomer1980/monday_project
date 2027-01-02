import subprocess
import time
while True:
    subprocess.run(["python", "C:/Users/toome/OracleSystems/monday_sovereign.py", "--query", "Autonomous Status Check"])
    time.sleep(300)
