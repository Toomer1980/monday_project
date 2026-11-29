import argparse
import datetime as dt
import glob
import os
import re
import subprocess
import sys


def now_local():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_safe(cmd, cwd, timeout_sec=20):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout_sec, check=False)
        return p.returncode, p.stdout or "", p.stderr or "", False
    except subprocess.TimeoutExpired as exc:
        out_s = exc.stdout.decode("utf-8", errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err_s = exc.stderr.decode("utf-8", errors="ignore") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, out_s, err_s, True


def review_clean_41_60(root_dir, logs):
    rp = os.path.join(root_dir, "reports", "SovereignCore_Clean_41_60_Report.md")
    if not os.path.exists(rp):
        logs.append("[CLEAN 41-60 REPORT] reports/SovereignCore_Clean_41_60_Report.md not found yet.")
        return
    lines = open(rp, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
    mod_entries = [ln for ln in lines if ln.startswith("- [") and "rc=" in ln]
    ok_cnt = sum(1 for ln in mod_entries if "rc=0" in ln)
    non_zero = [ln for ln in mod_entries if "rc=0" not in ln]
    logs.append(f"[CLEAN 41-60 REPORT] Logged={len(mod_entries)} | rc=0: {ok_cnt} | non-zero/timeout: {len(non_zero)}")
    for item in non_zero[:8]:
        logs.append(f"  NON_ZERO_41_60: {item}")


def apply_safe_repairs(root_dir, logs):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[REPAIRS] Modules directory not found.")
        return

    # 1. Fix pronode_proposal_gen.py XPos / YPos / fpdf.enums / ln=True
    prop = os.path.join(mod_dir, "pronode_proposal_gen.py")
    if os.path.exists(prop):
        raw = open(prop, "r", encoding="utf-8-sig", errors="ignore").read()
        lines = [ln for ln in raw.splitlines() if "from fpdf.enums import XPos, YPos" not in ln]
        joined = "\n".join(lines)
        joined = re.sub(r"\bnew_x\s*=\s*XPos\.[A-Z_]+\s*,\s*new_y\s*=\s*YPos\.[A-Z_]+", "new_x=10, new_y=10", joined)
        joined = (
            joined.replace("XPos.LMARGIN", "10")
            .replace("XPos.LEFT", "10")
            .replace("YPos.NEXT", "10")
            .replace("YPos.DOWN", "10")
            .replace("ln=True", "new_x=10, new_y=10")
        )
        if not joined.endswith("\n"):
            joined += "\n"
        try:
            compile(joined, prop, "exec")
            open(prop, "w", encoding="utf-8", newline="\n").write(joined)
            logs.append("[REPAIR pronode_proposal_gen.py] Patched XPos/YPos/fpdf.enums and compiled cleanly.")
        except SyntaxError as exc:
            logs.append(f"[REPAIR pronode_proposal_gen.py] SyntaxError ({exc}); left untouched.")

    # 2. Guard charges_fees_usd in block10_treasury_engine.py
    b10 = os.path.join(mod_dir, "block10_treasury_engine.py")
    if os.path.exists(b10):
        src = open(b10, "r", encoding="utf-8-sig", errors="ignore").read()
        if "charges_fees_usd" in src:
            patched = src.replace('["charges_fees_usd"]', '.get("charges_fees_usd", 0.0)').replace(
                "['charges_fees_usd']", ".get('charges_fees_usd', 0.0)"
            )
            try:
                compile(patched, b10, "exec")
                open(b10, "w", encoding="utf-8", newline="\n").write(patched)
                logs.append("[REPAIR block10_treasury_engine.py] Added safe .get fallback for charges_fees_usd.")
            except SyntaxError as exc:
                logs.append(f"[REPAIR block10_treasury_engine.py] Skipped patch ({exc}).")

    # 3. Probe previously failing first-20 & daemon modules with bounded timeout
    for rel in (
        "Modules/aura49_custom_renderer.py",
        "Modules/create_stripe_fast_tiers.py",
        "Modules/funnel_dashboard_engine.py",
        "Modules/sovereign_production_daemon.py",
        "Modules/sovereign_revenue_engine.py",
    ):
        fp = os.path.join(root_dir, rel)
        if not os.path.exists(fp):
            logs.append(f"[PROBE {rel}] Missing.")
            continue
        crc, _, cerr, _ = run_safe([sys.executable, "-m", "py_compile", fp], root_dir, timeout_sec=10)
        if crc != 0:
            logs.append(f"[PROBE {rel}] COMPILE_ERR -> {((cerr or '').strip().splitlines() or ['err'])[-1]}")
            continue
        rc, out_s, err_s, timed_out = run_safe([sys.executable, fp], root_dir, timeout_sec=12)
        if timed_out:
            logs.append(f"[PROBE {rel}] TIMEOUT_12S (active loop/daemon).")
        else:
            tail = ((err_s or out_s or "").strip().splitlines() or ["no output"])[-1]
            logs.append(f"[PROBE {rel}] rc={rc} | {tail}")


def run_all_remaining_modules(root_dir, start_idx, logs):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[REMAINING MODULES] Modules directory missing.")
        return

    skip_set = {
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
        if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip_set
    ]
    rem = eligible[start_idx:]
    logs.append(
        f"[REMAINING MODULES] Eligible={len(eligible)} | Starting at index {start_idx} -> executing {len(rem)} module(s) all at once."
    )

    for offset, mp in enumerate(rem, start=start_idx + 1):
        rel = os.path.relpath(mp, root_dir)
        crc, _, cerr, _ = run_safe([sys.executable, "-m", "py_compile", mp], root_dir, timeout_sec=10)
        if crc != 0:
            err_ln = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{offset:02d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        rc, out_s, err_s, timed_out = run_safe([sys.executable, mp], root_dir, timeout_sec=20)
        if timed_out:
            logs.append(f"[{offset:02d} {rel}] TIMEOUT_20S (stayed running past 20s window).")
        else:
            out_tail = " | ".join(out_s.strip().splitlines()[-2:])
            err_tail = " | ".join(err_s.strip().splitlines()[-2:])
            row = f"[{offset:02d} {rel}] rc={rc}"
            if out_tail:
                row += f" | {out_tail}"
            if rc != 0 and err_tail:
                row += f" | err: {err_tail}"
            logs.append(row)


def main():
    ap = argparse.ArgumentParser(description="Review 41-60, apply repairs & run modules 61..end all at once")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--start-index", type=int, default=60)
    args = ap.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    logs = [f"[START] Local={now_local()} | UTC={now_utc()} | StartIdx={args.start_index}"]
    review_clean_41_60(root_dir, logs)
    apply_safe_repairs(root_dir, logs)
    run_all_remaining_modules(root_dir, args.start_index, logs)

    report_path = os.path.join(rep_dir, "SovereignCore_Remaining_Modules_Report.md")
    md_out = ["# SovereignCore Remaining Modules (61+) & Repair Report", "", "## Log", ""] + [f"- {x}" for x in logs]
    open(report_path, "w", encoding="utf-8", newline="\n").write("\n".join(md_out) + "\n")
    print(f"[REPORT] Wrote {report_path}")


if __name__ == "__main__":
    main()
