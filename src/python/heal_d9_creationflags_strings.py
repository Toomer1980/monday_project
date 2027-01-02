import glob
import io
import os
import py_compile
import re
import shutil
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
BAK_DIR = os.path.join(ROOT, "backups", "d9_string_repair_bak")
os.makedirs(BAK_DIR, exist_ok=True)

fixed_files = []
for fp in sorted(glob.glob(os.path.join(MOD_DIR, "*.py"))):
    bn = os.path.basename(fp)
    if bn == "heal_d9_creationflags_strings.py":
        continue
    src = open(fp, encoding="utf-8-sig", errors="replace").read()
    if "creationflags=_NO_WIN_FLAG" not in src:
        continue

    lines = src.splitlines(keepends=True)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln))

    edits = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.STRING and "creationflags=_NO_WIN_FLAG" in tok.string:
                s_off = starts[tok.start[0] - 1] + tok.start[1]
                e_off = starts[tok.end[0] - 1] + tok.end[1]
                cleaned = re.sub(r",\s*creationflags=_NO_WIN_FLAG", "", tok.string)
                if cleaned != tok.string:
                    edits.append((s_off, e_off, cleaned))
    except tokenize.TokenError:
        continue

    if edits:
        shutil.copy2(fp, os.path.join(BAK_DIR, bn + ".bak"))
        patched = src
        for s_off, e_off, cleaned in reversed(edits):
            patched = patched[:s_off] + cleaned + patched[e_off:]
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(patched)
        try:
            py_compile.compile(fp, doraise=True)
            fixed_files.append(bn)
            print(f"  [HEALED STRING] {bn} ({len(edits)} corrupted string literal(s) fixed)")
        except Exception as exc:
            shutil.copy2(os.path.join(BAK_DIR, bn + ".bak"), fp)
            print(f"  [ROLLED BACK] {bn}: {exc}")

print(f"  [SUMMARY] Repaired {len(fixed_files)} module(s).")