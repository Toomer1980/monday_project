import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys


def run_hard(cmd, cwd, timeout_sec=15):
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


def review_action_debug_report(root, logs):
    rep_p = os.path.join(root, "reports", "SovereignCore_Action_Debug_DryRun_Report.md")
    if not os.path.exists(rep_p):
        logs.append("[REPORT REVIEW] reports/SovereignCore_Action_Debug_DryRun_Report.md not found on disk yet.")
        return
    lines = open(rep_p, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
    issues = [ln.strip() for ln in lines if any(k in ln for k in ("ERR", "KILLED", "ISSUE", "rc=1", "rc=124"))]
    logs.append(f"[REPORT REVIEW] Read {len(lines)} line(s) from SovereignCore_Action_Debug_DryRun_Report.md; flagged {len(issues)} issue line(s).")
    for it in issues[:12]:
        logs.append(f"  {it}")


def fix_exact_index_and_key_errors(root, logs):
    targets = [
        "Modules/aura49_custom_renderer.py",
        "Modules/create_stripe_fast_tiers.py",
        "Modules/funnel_dashboard_engine.py",
    ]
    for rel in targets:
        fp = os.path.join(root, rel)
        if not os.path.exists(fp):
            logs.append(f"[INDEX GUARD {rel}] Not found.")
            continue
        raw = open(fp, "r", encoding="utf-8-sig", errors="ignore").read()
        hit_lines = []
        for idx, ln in enumerate(raw.splitlines(), start=1):
            if re.search(r"\[\s*-?\d+\s*\]", ln):
                hit_lines.append(f"L{idx}: {ln.strip()}")
        logs.append(f"[INDEX SCAN {rel}] Found {len(hit_lines)} integer-index expression(s).")
        for h in hit_lines[:8]:
            logs.append(f"  {h}")

        if "def safe_item(" not in raw:
            helper = (
                "def safe_item(seq, idx, default=None):\n"
                "    try:\n"
                "        return seq[idx]\n"
                "    except (IndexError, KeyError, TypeError):\n"
                "        return default\n\n"
            )
            patched = helper + raw
            patched = re.sub(r"\bsys\.argv\s*\[\s*1\s*\]", 'safe_item(sys.argv, 1, "")', patched)
            try:
                compile(patched, fp, "exec")
                open(fp, "w", encoding="utf-8", newline="\n").write(patched)
                logs.append(f"[INDEX GUARD {rel}] Added safe_item() helper and guarded sys.argv[1] if present.")
            except SyntaxError as exc:
                logs.append(f"[INDEX GUARD {rel}] Skipped write due to SyntaxError: {exc}")

        rc, out_s, err_s, to = run_hard([sys.executable, fp], root, timeout_sec=12)
        tail = " | ".join((err_s or out_s or "").strip().splitlines()[-2:])
        logs.append(f"[INDEX TEST {rel}] rc={rc} timed_out={to}" + (f" | {tail}" if tail else ""))


def prepare_live_vault_upload_plan(root, logs):
    manifest_p = os.path.join(root, "reports", "Untracked_Vault_Queue_Manifest.json")
    full_mp4s = sorted(glob.glob(os.path.join(root, "Content_Vault_4D_Full", "*.mp4")))
    short_mp4s = sorted(glob.glob(os.path.join(root, "Content_Vault_4D_Shorts", "*.mp4")))
    up_json = os.path.join(root, "data", "youtube_ultra_4d5d_uploads.json")

    tracked = set()
    if os.path.exists(up_json):
        try:
            st = json.load(open(up_json, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(st, dict) and isinstance(st.get("uploaded_files"), dict):
                tracked.update(st["uploaded_files"].keys())
        except Exception as exc:
            logs.append(f"[VAULT PREP ERR] {exc}")

    untracked_s = [os.path.basename(p) for p in short_mp4s if os.path.basename(p) not in tracked]
    untracked_f = [os.path.basename(p) for p in full_mp4s if os.path.basename(p) not in tracked]
    open(manifest_p, "w", encoding="utf-8", newline="\n").write(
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

    tok_files = [
        p for p in glob.glob(os.path.join(root, "**", "*token*.json"), recursive=True)
        if os.path.isfile(p)
    ]
    logs.append(
        f"[VAULT PREP] Untracked Shorts={len(untracked_s)} | Untracked Full={len(untracked_f)} | "
        f"Tracked={len(tracked)} | Token JSON files found={len(tok_files)}"
    )

    prep_script = os.path.join(root, "Modules", "run_live_vault_uploads_when_ready.py")
    open(prep_script, "w", encoding="utf-8", newline="\n").write(
        "import argparse, json, os, subprocess, sys\n\n"
        "def main():\n"
        "    ap = argparse.ArgumentParser(description='Publish untracked vault videos once OAuth is refreshed')\n"
        "    ap.add_argument('--mode', choices=['short', 'full', 'both'], default='both')\n"
        "    ap.add_argument('--count', type=int, default=3)\n"
        "    ap.add_argument('--execute', action='store_true', help='Actually call auto_publish_vault_queue.py')\n"
        "    args = ap.parse_args()\n"
        "    root = os.getcwd()\n"
        "    mf = os.path.join(root, 'reports', 'Untracked_Vault_Queue_Manifest.json')\n"
        "    if not os.path.exists(mf):\n"
        "        print('[ERR] Missing Untracked_Vault_Queue_Manifest.json')\n"
        "        sys.exit(1)\n"
        "    d = json.load(open(mf, 'r', encoding='utf-8-sig', errors='ignore'))\n"
        "    print(f\"[READY QUEUE] untracked_shorts={len(d.get('untracked_shorts') or [])} | untracked_full={len(d.get('untracked_full') or [])}\")\n"
        "    if not args.execute:\n"
        "        print('[STAGED] Pass --execute after refreshing YouTube OAuth token.')\n"
        "        return\n"
        "    pub = os.path.join(root, 'Modules', 'auto_publish_vault_queue.py')\n"
        "    if args.mode in ('short', 'both'):\n"
        "        subprocess.run([sys.executable, pub, '--mode', 'short', '--count', str(args.count)], cwd=root, check=False)\n"
        "    if args.mode in ('full', 'both'):\n"
        "        subprocess.run([sys.executable, pub, '--mode', 'full', '--count', str(args.count)], cwd=root, check=False)\n\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    logs.append(f"[VAULT PREP] Wrote staged uploader helper -> {prep_script}")


def run_up_to_500_modules_and_revenue_audit(root, start_idx, max_count, logs):
    mod_dir = os.path.join(root, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[500-MODS] Modules folder missing.")
        return

    skip_names = {
        "solve_500_and_fixes.py",
        "run_live_vault_uploads_when_ready.py",
        "action_plan_debug_dryrun.py",
        "inspect_100_and_manifest.py",
        "upload_from_manifest.py",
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

    eligible = [
        p
        for p in sorted(glob.glob(os.path.join(mod_dir, "*.py")))
        if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip_names
    ]
    selected = eligible[start_idx : start_idx + max_count]
    ok_c = 0
    err_c = 0
    kill_c = 0
    rev_mods = []

    logs.append(
        f"[500-MODS] Eligible={len(eligible)} | StartIdx={start_idx} | Running {len(selected)} module(s) (cap={max_count})."
    )

    for offset, mp in enumerate(selected, start=start_idx + 1):
        bname = os.path.basename(mp).lower()
        if any(k in bname for k in ("revenue", "stripe", "treasury", "b2b", "proposal", "store", "merch", "aura", "funnel")):
            rev_mods.append(os.path.basename(mp))

        rel = os.path.relpath(mp, root)
        crc, _, cerr, _ = run_hard([sys.executable, "-m", "py_compile", mp], root, timeout_sec=10)
        if crc != 0:
            err_c += 1
            err_ln = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{offset:03d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        rc, out_s, err_s, timed_out = run_hard([sys.executable, mp], root, timeout_sec=15)
        if timed_out:
            kill_c += 1
            logs.append(f"[{offset:03d} {rel}] KILLED_15S")
        else:
            if rc == 0:
                ok_c += 1
            else:
                err_c += 1
            tail = " | ".join((err_s or out_s or "").strip().splitlines()[-2:])
            logs.append(f"[{offset:03d} {rel}] rc={rc}" + (f" | {tail}" if tail else ""))

    logs.append(f"[500-MODS SUMMARY] rc=0: {ok_c} | non-zero/compile: {err_c} | killed_15s: {kill_c}")
    logs.append(f"[REVENUE STREAMS ASSIMILATED] {len(rev_mods)} revenue/commerce/outreach module(s): {', '.join(rev_mods[:18])}")


def main():
    ap = argparse.ArgumentParser(description="Review action report, fix index errors, prep vault uploads & run up to 500 mods")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--start-index", type=int, default=0)
    ap.add_argument("--max-count", type=int, default=500)
    args = ap.parse_args()

    root = args.root
    os.makedirs(root, exist_ok=True)
    os.chdir(root)
    os.makedirs(os.path.join(root, "reports"), exist_ok=True)

    logs = [
        f"[START] Local={dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"UTC={dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    ]
    review_action_debug_report(root, logs)
    fix_exact_index_and_key_errors(root, logs)
    prepare_live_vault_upload_plan(root, logs)
    run_up_to_500_modules_and_revenue_audit(root, args.start_index, args.max_count, logs)

    out_md = os.path.join(root, "reports", "SovereignCore_500Mods_And_Revenue_Report.md")
    open(out_md, "w", encoding="utf-8", newline="\n").write(
        "# SovereignCore 500-Module Execution, Index Fixes, Vault Prep & Revenue Audit\n\n"
        + "\n".join("- " + x for x in logs)
        + "\n"
    )
    print(f"[REPORT] Wrote {out_md}")


if __name__ == "__main__":
    main()
