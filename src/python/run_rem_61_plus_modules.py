import datetime as dt, glob, json, os, re, subprocess, sys

def run_kill(cmd, cwd, t=18):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=t, check=False)
        return p.returncode, (p.stdout or ""), (p.stderr or ""), False
    except subprocess.TimeoutExpired as exc:
        try:
            if exc.process is not None:
                exc.process.kill()
                exc.process.communicate(timeout=3)
        except Exception:
            pass
        return 124, "", "", True

root = os.getcwd()
logs = [f"[START] {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"]
pub_py = os.path.join(root, "Modules", "auto_publish_vault_queue.py")
up_json = os.path.join(root, "data", "youtube_ultra_4d5d_uploads.json")
full_n = len(glob.glob(os.path.join(root, "Content_Vault_4D_Full", "*.mp4")))
short_n = len(glob.glob(os.path.join(root, "Content_Vault_4D_Shorts", "*.mp4")))
logs.append(f"[VAULT] Full={full_n} MP4(s) | Shorts={short_n} MP4(s)")
if os.path.exists(up_json):
    try:
        st = json.load(open(up_json, "r", encoding="utf-8-sig", errors="ignore"))
        logs.append(f"[UPLOAD JSON] uploaded_files={len((st.get('uploaded_files') or {}))} | keys={list(st.keys())}")
    except Exception as e:
        logs.append(f"[UPLOAD JSON ERR] {e}")
if os.path.exists(pub_py):
    hits = [f"L{i}: {ln.strip()}" for i, ln in enumerate(open(pub_py, "r", encoding="utf-8-sig", errors="ignore").read().splitlines(), 1) if any(k in ln.lower() for k in ("uploaded_files", "already uploaded", "vault", "short", "full", "glob", "endswith"))]
    logs.append(f"[VAULT FILTER LINES] {len(hits)} match(es)")
    logs.extend("  " + h for h in hits[:12])

skip = {"run_rem_61_plus.py", "sovereign_complete_runner.py", "sovereign_remaining_inspect.py", "sovereign_remaining_all_at_once.py", "sovereign_clean_41_60.py", "sovereign_deep_fix_41_60.py", "sovereign_batch21_40_runner.py", "sovereign_self_contained_suite.py", "sovereign_mods_21_to_40.py", "sovereign_repair_first20.py", "sovereign_next20_suite.py", "sovereign_intricate_suite.py", "sovereign_clean_runner.py", "zero_click_omega_runner.py", "b2b_client_acquisition_engine.py"}
mods = [p for p in sorted(glob.glob(os.path.join(root, "Modules", "*.py"))) if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip]
rem = mods[60:]
logs.append(f"[REMAINING] Eligible={len(mods)} | Running {len(rem)} module(s) from index 60")
for idx, mp in enumerate(rem, start=61):
    rel = os.path.relpath(mp, root)
    crc, _, cerr, _ = run_kill([sys.executable, "-m", "py_compile", mp], root, 10)
    if crc != 0:
        logs.append(f"[{idx:02d} {rel}] COMPILE_ERR -> {((cerr or '').strip().splitlines() or ['err'])[-1]}")
        continue
    rc, out_s, err_s, to = run_kill([sys.executable, mp], root, 18)
    if to:
        logs.append(f"[{idx:02d} {rel}] KILLED_18S (stayed open past 18s)")
    else:
        tail = " | ".join((err_s or out_s or "").strip().splitlines()[-2:])
        logs.append(f"[{idx:02d} {rel}] rc={rc}" + (f" | {tail}" if tail else ""))

rep = os.path.join(root, "reports", "SovereignCore_Remaining_And_VaultInspect_Report.md")
open(rep, "w", encoding="utf-8", newline="\n").write("# Remaining Modules & Vault Audit\n\n" + "\n".join("- " + x for x in logs) + "\n")
print("[REPORT]", rep)
