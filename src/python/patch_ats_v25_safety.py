import os
import py_compile
import re
import shutil

ATS_FP = r"C:\SovereignCore_Vault\bin\precision_ats_solver_v19.py"
if not os.path.exists(ATS_FP):
    print(f"  [SKIP] {ATS_FP} not found.")
    raise SystemExit(0)

bak = ATS_FP + ".pre_safety_patch.bak"
if not os.path.exists(bak):
    shutil.copy2(ATS_FP, bak)

src = open(ATS_FP, encoding="utf-8-sig", errors="replace").read()
orig = src
notes = []

# 1. Never auto-select "I am not a protected veteran" -> default to "I decline to self-identify"
if "I am not a protected veteran" in src:
    src = src.replace("I am not a protected veteran", "I decline to self-identify")
    notes.append("Veteran radio -> 'I decline to self-identify'")

# 2. Prevent putting GitHub URL into LinkedIn fields
old_li = re.findall(r'(["\']linkedin["\']\s*:\s*["\']https?://github\.com/[^"\']+["\'])', src, flags=re.I)
if old_li:
    src = re.sub(r'(["\']linkedin["\']\s*:\s*)["\']https?://github\.com/[^"\']+["\']', r'\1""', src, flags=re.I)
    notes.append("Cleared GitHub URL from LinkedIn profile mapping")

# 3. Ensure non-NY Hybrid roles (San Francisco / Bellevue / San Jose) are skipped just like On-site
if "on-site" in src.lower() and "bellevue" not in src.lower():
    src = src.replace('"san francisco"', '"san francisco", "san jose", "bellevue", "seattle"')
    src = src.replace("'san francisco'", "'san francisco', 'san jose', 'bellevue', 'seattle'")
    notes.append("Added San Jose/Bellevue/Seattle to non-NY geo filter")

if src != orig:
    with open(ATS_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    try:
        py_compile.compile(ATS_FP, doraise=True)
        print("  [PATCHED ATS] " + " | ".join(notes))
    except Exception as ex:
        shutil.copy2(bak, ATS_FP)
        print(f"  [REVERTED ATS] Compile error ({ex}); restored clean backup.")
else:
    print("  [INFO] ATS solver had no direct string matches; inspect LinkedIn/Hybrid/Veteran fields before next Submit.")
