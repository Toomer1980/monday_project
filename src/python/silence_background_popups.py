import os
import py_compile
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
TARGETS = (
    "sovereign_100pt_autonomous_orchestrator.py",
    "sovereign_100block_engine.py",
    "heal_week09_and_b2b_bounces.py",
    "distributed_node_dispatcher.py",
)

for fn in TARGETS:
    fp = os.path.join(MOD_DIR, fn)
    if not os.path.exists(fp):
        continue
    src = open(fp, encoding="utf-8-sig", errors="replace").read()
    if "_NO_WIN_FLAG" in src:
        print(f"  [OK] {fn} already silent.")
        continue
    orig = src
    src = "_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)\n" + src
    # Add creationflags=_NO_WIN_FLAG to subprocess.run/check_output calls lacking creationflags
    def add_flag(m):
        blk = m.group(0)
        if "creationflags" in blk:
            return blk
        return blk[:-1] + ", creationflags=_NO_WIN_FLAG)"
    src = re.sub(r"subprocess\.(?:run|check_output)\([^)]*\)", add_flag, src)
    if src != orig:
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        try:
            py_compile.compile(fp, doraise=True)
            print(f"  [SILENCED] {fn} -> zero black ffprobe/powershell popup windows.")
        except Exception as ex:
            with open(fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(orig)
            print(f"  [SKIP] {fn} ({ex})")
