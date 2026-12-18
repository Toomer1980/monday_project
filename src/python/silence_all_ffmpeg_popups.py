import glob
import os
import py_compile
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
BAK_DIR = os.path.join(ROOT, "backups", "ffmpeg_silent_bak")
os.makedirs(BAK_DIR, exist_ok=True)

patched = 0
for fp in sorted(glob.glob(os.path.join(MOD_DIR, "*.py"))):
    bn = os.path.basename(fp)
    if bn in ("silence_all_ffmpeg_popups.py", "silence_background_popups.py"):
        continue
    src = open(fp, encoding="utf-8-sig", errors="replace").read()
    if not any(k in src.lower() for k in ("ffmpeg", "ffprobe", "nvidia-smi", "powershell")):
        continue
    if "CREATE_NO_WINDOW" in src and "creationflags" in src:
        continue
    orig = src
    if "_NO_WIN_FLAG" not in src:
        src = "_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)\n" + src

    def _inject(m):
        blk = m.group(0)
        if "creationflags" in blk:
            return blk
        return blk[:-1] + ", creationflags=_NO_WIN_FLAG)"

    src = re.sub(r"subprocess\.(?:run|Popen|check_output)\([^()]*\)", _inject, src)
    if src != orig:
        shutil.copy2(fp, os.path.join(BAK_DIR, bn + ".bak"))
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        try:
            py_compile.compile(fp, doraise=True)
            patched += 1
            print(f"  [SILENCED] {bn}")
        except Exception:
            shutil.copy2(os.path.join(BAK_DIR, bn + ".bak"), fp)
print(f"  [SUMMARY] Silenced popup windows in {patched} additional module(s).")
