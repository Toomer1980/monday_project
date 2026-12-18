import datetime as dt
import glob
import json
import os
import subprocess
import sys


def run_hard_timeout(cmd, cwd, timeout_sec=15):
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    try:
        out_s, err_s = proc.communicate(timeout=timeout_sec)
        return proc.returncode, out_s or "", err_s or "", False
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                text=True,
                check=False,
            )
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            out_s, err_s = proc.communicate(timeout=3)
        except Exception:
            out_s, err_s = "", ""
        return 124, out_s or "", err_s or "", True


def main():
    root = os.getcwd()
    logs = [
        f"[START] Local={dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"UTC={dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    ]

    rep_dir = os.path.join(root, "reports")
    for rname in (
        "SovereignCore_Master_100Mods_Complete_Report.md",
        "SovereignCore_Remaining_And_VaultInspect_Report.md",
        "SovereignCore_Clean_41_60_Report.md",
    ):
        rp = os.path.join(rep_dir, rname)
        if os.path.exists(rp):
            logs.append(f"[EXISTING REPORT] {rname} ({os.path.getsize(rp)} bytes)")
        else:
            logs.append(f"[MISSING REPORT] {rname} (not created yet)")

    full_mp4s = sorted(glob.glob(os.path.join(root, "Content_Vault_4D_Full", "*.mp4")))
    short_mp4s = sorted(glob.glob(os.path.join(root, "Content_Vault_4D_Shorts", "*.mp4")))
    up_json = os.path.join(root, "data", "youtube_ultra_4d5d_uploads.json")
    tracked = set()
    if os.path.exists(up_json):
        try:
            st = json.load(open(up_json, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(st, dict):
                up_map = st.get("uploaded_files") or {}
                if isinstance(up_map, dict):
                    tracked.update(up_map.keys())
        except Exception as exc:
            logs.append(f"[UPLOAD JSON ERR] {exc}")

    untracked_s = [os.path.basename(p) for p in short_mp4s if os.path.basename(p) not in tracked]
    untracked_f = [os.path.basename(p) for p in full_mp4s if os.path.basename(p) not in tracked]
    logs.append(
        f"[VAULT AUDIT] Full={len(full_mp4s)} (untracked={len(untracked_f)}) | "
        f"Shorts={len(short_mp4s)} (untracked={len(untracked_s)}) | tracked={len(tracked)}"
    )

    manifest_path = os.path.join(rep_dir, "Untracked_Vault_Queue_Manifest.json")
    open(manifest_path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(
            {
                "tracked_count": len(tracked),
                "untracked_shorts_count": len(untracked_s),
                "untracked_full_count": len(untracked_f),
                "untracked_shorts": untracked_s,
                "untracked_full": untracked_f,
            },
            indent=2,
        )
        + "\n"
    )
    logs.append(f"[MANIFEST] Wrote {manifest_path}")

    skip_names = {
        "run_next100_and_vault.py",
        "run_master_100_check.py",
        "run_rem_61_plus.py",
        "sovereign_master_100_runner.py",
        "sovereign_master_vault_100.py",
        "sovereign_complete_runner.py",
        "sovereign_remaining_inspect.py",
        "sovereign_remaining_all_at_once.py",
        "sovereign_clean_41_60.py",
        "sovereign_deep_fix_41_60.py",
        "sovereign_batch21_40_runner.py",
        "sovereign_self_contained_suite.py",
        "sovereign_mods_21_to_40.py",
        "sovereign_repair_first20.py",
        "sovereign_next20_suite.py",
        "sovereign_intricate_suite.py",
        "sovereign_clean_runner.py",
        "zero_click_omega_runner.py",
        "b2b_client_acquisition_engine.py",
    }

    mod_dir = os.path.join(root, "Modules")
    eligible = [
        p
        for p in sorted(glob.glob(os.path.join(mod_dir, "*.py")))
        if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip_names
    ]

    batch = eligible[:100]
    ok_c = 0
    err_c = 0
    kill_c = 0
    logs.append(f"[MODULES] Eligible total={len(eligible)} | Executing {len(batch)} module(s) with 15s hard kill.")

    for idx, mp in enumerate(batch, start=1):
        rel = os.path.relpath(mp, root)
        crc, _, cerr, _ = run_hard_timeout([sys.executable, "-m", "py_compile", mp], root, timeout_sec=10)
        if crc != 0:
            err_c += 1
            err_ln = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{idx:03d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        rc, out_s, err_s, timed_out = run_hard_timeout([sys.executable, mp], root, timeout_sec=15)
        if timed_out:
            kill_c += 1
            logs.append(f"[{idx:03d} {rel}] KILLED_15S (stayed open past 15s)")
        else:
            if rc == 0:
                ok_c += 1
            else:
                err_c += 1
            tail = " | ".join((err_s or out_s or "").strip().splitlines()[-2:])
            logs.append(f"[{idx:03d} {rel}] rc={rc}" + (f" | {tail}" if tail else ""))

    logs.append(f"[SUMMARY] rc=0: {ok_c} | non-zero/compile: {err_c} | killed_15s: {kill_c}")
    out_md = os.path.join(rep_dir, "SovereignCore_Next100_And_Vault_Report.md")
    open(out_md, "w", encoding="utf-8", newline="\n").write(
        "# SovereignCore 100-Module & Vault Audit Report\n\n" + "\n".join("- " + x for x in logs) + "\n"
    )
    print(f"[REPORT] Wrote {out_md}")


if __name__ == "__main__":
    main()
