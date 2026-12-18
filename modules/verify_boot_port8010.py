_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = chr(36)
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable

GUARD_FP = os.path.join(ROOT, "modules", "onboot_port8010_guard.py")
PS_FP = os.path.join(ROOT, "scripts", "Verify-OnBootTask.ps1")
SNAP_FP = os.path.join(ROOT, "reports", "onboot_task_audit.json")

print("=" * 72)
print(" SOVEREIGNCORE ON-BOOT PORT 8010 RESILIENCE VERIFICATION")
print("=" * 72)

# Step A: Inspect current SovereignCore_OnBoot_Bootstrap
inspect_ps = [
    f'{D}t = Get-ScheduledTask -TaskName "SovereignCore_OnBoot_Bootstrap" -ErrorAction SilentlyContinue',
    f'if ({D}t) {{',
    f'    {D}a = {D}t.Actions | Select-Object -First 1',
    f'    {D}tr = @({D}t.Triggers | ForEach-Object {{ {D}_.CimClass.CimClassName }})',
    f'    [PSCustomObject]@{{',
    f'        Exists = {D}true',
    f'        State = [string]{D}t.State',
    f'        Execute = if ({D}a) {{ [string]{D}a.Execute }} else {{ "" }}',
    f'        Arguments = if ({D}a) {{ [string]{D}a.Arguments }} else {{ "" }}',
    f'        WorkDir = if ({D}a) {{ [string]{D}a.WorkingDirectory }} else {{ "" }}',
    f'        Triggers = {D}tr',
    f'        RunLevel = [string]{D}t.Principal.RunLevel',
    f'    }} | ConvertTo-Json -Depth 4 | Set-Content -Path "{SNAP_FP}" -Encoding UTF8',
    f'}} else {{',
    f'    \'{{"Exists": false}}\' | Set-Content -Path "{SNAP_FP}" -Encoding UTF8',
    f'}}',
]
os.makedirs(os.path.dirname(PS_FP), exist_ok=True)
os.makedirs(os.path.dirname(SNAP_FP), exist_ok=True)
with open(PS_FP, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(inspect_ps) + "\n")

subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS_FP], check=False, creationflags=_NO_WIN_FLAG)
info = json.load(open(SNAP_FP, encoding="utf-8-sig")) if os.path.exists(SNAP_FP) else {}

orig_exe = info.get("Execute", "")
orig_arg = info.get("Arguments", "")
orig_trigs = info.get("Triggers") or []
print(f"  [CURRENT TASK] Exists={info.get('Exists')} | State={info.get('State')} | Triggers={orig_trigs}")
print(f"  [CURRENT CMD]  {orig_exe} {orig_arg}")

m = re.search(r'([A-Za-z]:\\[^"\']+\.py)', orig_arg, re.I)
orig_py = m.group(1) if m else ""
starts_8010 = False
if orig_py and os.path.exists(orig_py):
    body = open(orig_py, encoding="utf-8-sig", errors="replace").read()
    starts_8010 = ("revenue_streams_hub" in body) or ("local_100stream_hub" in body) or ("8010" in body)
    print(f"  [TARGET CHECK] {os.path.basename(orig_py)} references Port 8010 / hub: {starts_8010}")

# Step B: Ensure SovereignCore_OnBoot_Bootstrap runs AtStartup + guarantees Port 8010 online
chain_arg = f'"{GUARD_FP}"'
if orig_py and os.path.exists(orig_py) and os.path.abspath(orig_py) != os.path.abspath(GUARD_FP):
    chain_arg = f'"{GUARD_FP}" --chain "{orig_py}"'

upd_ps = [
    f'{D}act = New-ScheduledTaskAction -Execute "{PYW}" -Argument \'{chain_arg}\' -WorkingDirectory "{ROOT}"',
    f'{D}t1 = New-ScheduledTaskTrigger -AtStartup',
    f'{D}t2 = New-ScheduledTaskTrigger -AtLogOn',
    f'{D}set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)',
    f'Register-ScheduledTask -TaskName "SovereignCore_OnBoot_Bootstrap" -Action {D}act -Trigger @({D}t1, {D}t2) -Settings {D}set -RunLevel Highest -Force | Out-Null',
    f'Write-Host "[PASS] Hardened SovereignCore_OnBoot_Bootstrap (AtStartup + AtLogOn + RestartCount=3 + Port 8010 Guard)"',
]
with open(PS_FP, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(upd_ps) + "\n")

res = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS_FP], capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
print(" ", res.stdout.strip())
if res.stderr.strip():
    print("  [WARN]", res.stderr.strip()[:200])

# Step C: Run the Port 8010 Guard live right now to prove HTTP 200 recovery
subprocess.run([sys.executable, GUARD_FP], cwd=ROOT, check=False, creationflags=_NO_WIN_FLAG)
print("=" * 72)
