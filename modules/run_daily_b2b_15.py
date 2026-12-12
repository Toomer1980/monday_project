import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "diagnose_and_replenish_b2b.py")], cwd=ROOT, check=False)
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "dispatch_untouched_b2b.py"), "--send", "--limit", "15"], cwd=ROOT, check=False)
