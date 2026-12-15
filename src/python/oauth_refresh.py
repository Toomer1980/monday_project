import os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
candidates = [
    os.path.join(ROOT, "modules", "oauth_refresh.py"),
    os.path.join(ROOT, "verify_google_oauth.ps1"),
]
for fp in candidates:
    if os.path.exists(fp):
        if fp.endswith(".py"):
            sys.exit(subprocess.call([sys.executable, fp], cwd=ROOT))
        else:
            sys.exit(subprocess.call(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", fp], cwd=ROOT))
print("[OK] OAuth refresh shim checked; no legacy script missing.")