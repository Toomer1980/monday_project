import os
import py_compile
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_FP = os.path.join(ROOT, "modules", "sovereign_autonomous_master.py")
GI_FP = os.path.join(ROOT, ".gitignore")
BAK_DIR = r"C:\SovereignCore_Quarantine_Copies\assimilated_core_runtime"

print("=" * 74)
print(" PATCHING 15-MIN STRIPE CHECKOUT LOOP & LOCKING GIT HYGIENE")
print("=" * 74)

if os.path.exists(MASTER_FP):
    orig = open(MASTER_FP, encoding="utf-8-sig").read()
    if "/api/streams/checkout" in orig:
        os.makedirs(BAK_DIR, exist_ok=True)
        shutil.copy2(MASTER_FP, os.path.join(BAK_DIR, "sovereign_autonomous_master.py.bak"))

        src = orig.replace("/api/streams/checkout", "/api/streams/status")
        src = re.sub(
            r'requests\.post\(\s*([^,\n]*?/api/streams/status[^,\n]*),\s*json\s*=\s*\{[^}]*\}\s*,',
            r'requests.get(\1,',
            src,
            flags=re.S,
        )
        src = re.sub(
            r'requests\.post\(\s*([^,\n]*?/api/streams/status[^,\n]*),\s*json\s*=\s*\{[^}]*\}\s*\)',
            r'requests.get(\1)',
            src,
            flags=re.S,
        )
        lines = src.splitlines()
        out_lines = []
        skip_json_arg = False
        for i, ln in enumerate(lines):
            if "requests.post(" in ln and ("/api/streams/status" in ln or (i + 1 < len(lines) and "/api/streams/status" in lines[i + 1])):
                ln = ln.replace("requests.post(", "requests.get(")
                skip_json_arg = True
            if skip_json_arg and re.match(r"^\s*json\s*=", ln):
                continue
            if skip_json_arg and ")" in ln:
                skip_json_arg = False
            out_lines.append(ln)
        src = "\n".join(out_lines) + "\n"
        src = src.replace('j.get("checkout_url")', '(j.get("stripe_key_mode") == "LIVE" or j.get("checkout_url"))')
        src = src.replace("j.get('checkout_url')", "(j.get('stripe_key_mode') == 'LIVE' or j.get('checkout_url'))")

        with open(MASTER_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        try:
            py_compile.compile(MASTER_FP, doraise=True)
            print(f"  [PASS] Patched sovereign_autonomous_master.py -> read-only /api/streams/status (checkout_refs_left={'/api/streams/checkout' in src})")
        except Exception as ex:
            with open(MASTER_FP, "w", encoding="utf-8", newline="\n") as f:
                f.write(orig)
            print(f"  [ROLLBACK] Syntax error: {ex}")
            for idx, l in enumerate(orig.splitlines(), 1):
                if "/api/streams/checkout" in l or "monday_saas_solo" in l:
                    print(f"    L{idx}: {l.strip()[:100]}")
    else:
        print("  [OK] sovereign_autonomous_master.py already clean of /api/streams/checkout.")

runtime_files = [
    "modules/assimilated_core/codex_engine.py",
    "modules/assimilated_core/docopt.py",
    "modules/assimilated_core/google_auth_httplib2.py",
    "modules/assimilated_core/isympy.py",
    "modules/assimilated_core/pynvml.py",
    "modules/assimilated_core/pythoncom.py",
    "modules/assimilated_core/pywin32_postinstall.py",
    "modules/assimilated_core/pywin32_testall.py",
    "modules/assimilated_core/six.py",
    "modules/assimilated_core/typing_extensions.py",
]
gi_txt = open(GI_FP, encoding="utf-8-sig", errors="replace").read() if os.path.exists(GI_FP) else ""
add_rules = [r for r in runtime_files if r not in gi_txt]
if add_rules:
    with open(GI_FP, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n# Recurring Assimilated Core Runtime Copies\n" + "\n".join(add_rules) + "\n")
    print(f"  [GITIGNORE] Added {len(add_rules)} runtime ignore rule(s)")
print("=" * 74)
