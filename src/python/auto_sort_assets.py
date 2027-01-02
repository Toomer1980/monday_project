import subprocess, sys
from pathlib import Path
scour = Path(__file__).resolve().parent / "face_id_scour_thomas.py"
print("[SAFEGUARD] Redirecting legacy auto_sort_assets.py -> Face-ID locked scourer.")
sys.exit(subprocess.call([sys.executable, str(scour)]))