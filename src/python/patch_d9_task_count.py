_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import os, py_compile, re
fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sovereign_100pt_autonomous_orchestrator.py")
if os.path.exists(fp):
    s = open(fp, encoding="utf-8-sig").read()
    s2 = re.sub(
        r'\$t\s*=\s*Get-ScheduledTask\s+-TaskName\s+\x27SovereignCore\*\x27\s+-ErrorAction\s+SilentlyContinue;',
        "$t = @(Get-ScheduledTask -TaskName 'SovereignCore*' -ErrorAction SilentlyContinue);",
        s,
    )
    s2 = s2.replace("$bare = ($t |", "$bare = @($t |")
    s2 = s2.replace("$en = ($t |", "$en = @($t |")
    if s2 != s:
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(s2)
        py_compile.compile(fp, doraise=True)
        print("  [FIXED] D9-81/82 PowerShell 5.1 @() array counting patched.")
    else:
        print("  [OK] D9-81/82 already patched.")
