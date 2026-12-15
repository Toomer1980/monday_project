import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys


def now_local():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_cmd_safe(cmd, cwd, timeout_sec=20):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout_sec, check=False)
        return p.returncode, p.stdout or "", p.stderr or "", False
    except subprocess.TimeoutExpired as exc:
        out_txt = exc.stdout.decode("utf-8", errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err_txt = exc.stderr.decode("utf-8", errors="ignore") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, out_txt, err_txt, True


def summarize_prior_reports(root_dir, logs):
    for rname in (
        "SovereignCore_Batch21_40_Clean_Report.md",
        "SovereignCore_Mods_21_40_Report.md",
        "SovereignCore_DeepFix_41_60_Report.md",
    ):
        rp = os.path.join(root_dir, "reports", rname)
        if not os.path.exists(rp):
            logs.append(f"[PRIOR REPORT {rname}] Not found on disk.")
            continue
        lines = open(rp, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
        mod_rows = [ln for ln in lines if ln.startswith("- [") and "rc=" in ln]
        ok = sum(1 for ln in mod_rows if "rc=0" in ln)
        bad = [ln for ln in mod_rows if "rc=0" not in ln]
        logs.append(f"[PRIOR REPORT {rname}] Logged={len(mod_rows)} | rc=0: {ok} | non-zero/err: {len(bad)}")
        for b in bad[:6]:
            logs.append(f"  NON_ZERO: {b}")


def repair_first20_and_daemons(root_dir, logs):
    prop = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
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
            logs.append("[FIX pronode_proposal_gen.py] Patched XPos/YPos/fpdf.enums and compiled cleanly.")
        except SyntaxError as exc:
            logs.append(f"[FIX pronode_proposal_gen.py] SyntaxError ({exc}); left untouched.")
    else:
        logs.append("[FIX pronode_proposal_gen.py] File missing.")

    b10 = os.path.join(root_dir, "Modules", "block10_treasury_engine.py")
    if os.path.exists(b10):
        src = open(b10, "r", encoding="utf-8-sig", errors="ignore").read()
        if "charges_fees_usd" in src:
            patched = src.replace('["charges_fees_usd"]', '.get("charges_fees_usd", 0.0)').replace(
                "['charges_fees_usd']", ".get('charges_fees_usd', 0.0)"
            )
            try:
                compile(patched, b10, "exec")
                open(b10, "w", encoding="utf-8", newline="\n").write(patched)
                logs.append("[FIX block10_treasury_engine.py] Added safe .get fallback for charges_fees_usd.")
            except SyntaxError as exc:
                logs.append(f"[FIX block10_treasury_engine.py] Patch skipped ({exc}).")

    for rel in (
        "Modules/aura49_custom_renderer.py",
        "Modules/create_stripe_fast_tiers.py",
        "Modules/funnel_dashboard_engine.py",
        "Modules/sovereign_production_daemon.py",
        "Modules/sovereign_revenue_engine.py",
    ):
        fp = os.path.join(root_dir, rel)
        if not os.path.exists(fp):
            logs.append(f"[AUDIT {rel}] Not found.")
            continue
        crc, _, cerr, _ = run_cmd_safe([sys.executable, "-m", "py_compile", fp], root_dir, timeout_sec=10)
        if crc != 0:
            err = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[AUDIT {rel}] COMPILE_ERR -> {err}")
            continue
        rc, out_s, err_s, timed_out = run_cmd_safe([sys.executable, fp], root_dir, timeout_sec=12)
        if timed_out:
            logs.append(f"[AUDIT {rel}] TIMEOUT_12S (stayed open past 12s window).")
        else:
            tail = ((err_s or out_s or "").strip().splitlines() or ["no output"])[-1]
            logs.append(f"[AUDIT {rel}] rc={rc} | {tail}")


def inspect_vault_skip_reasons(root_dir, logs):
    pub_file = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    up_file = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")
    full_dir = os.path.join(root_dir, "Content_Vault_4D_Full")
    short_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")

    full_mp4s = sorted(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else []
    short_mp4s = sorted(glob.glob(os.path.join(short_dir, "*.mp4"))) if os.path.isdir(short_dir) else []
    logs.append(f"[VAULT INVENTORY] Full={len(full_mp4s)} MP4(s) | Shorts={len(short_mp4s)} MP4(s)")

    if os.path.exists(up_file):
        try:
            st = json.load(open(up_file, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(st, dict):
                up_keys = list((st.get("uploaded_files") or {}).keys())
                unlisted = st.get("unlisted_old_ids") or []
                logs.append(f"[UPLOAD TRACKER] uploaded_files={len(up_keys)} | unlisted_old_ids={len(unlisted)}")
        except Exception as exc:
            logs.append(f"[UPLOAD TRACKER] Read error: {exc}")

    if os.path.exists(pub_file):
        plines = open(pub_file, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
        filter_hits = []
        for i, ln in enumerate(plines, start=1):
            low = ln.lower()
            if any(
                tok in low
                for tok in (
                    "uploaded_files",
                    "already uploaded",
                    "vault",
                    "short",
                    "full",
                    "glob",
                    "endswith",
                    "progress",
                    "remaster",
                )
            ):
                filter_hits.append(f"L{i}: {ln.strip()}")
        logs.append(f"[VAULT PUBLISHER] Found {len(filter_hits)} queue/filter line(s) in auto_publish_vault_queue.py.")
        for fh in filter_hits[:14]:
            logs.append(f"  {fh}")


def run_mods_41_to_60(root_dir, start_idx, count, logs):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[MODS 41-60] Modules folder missing.")
        return

    skip_names = {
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

    all_mods = [
        p
        for p in sorted(glob.glob(os.path.join(mod_dir, "*.py")))
        if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip_names
    ]
    batch = all_mods[start_idx : start_idx + count]
    logs.append(
        f"[MODS 41-60] Eligible={len(all_mods)} | Indices={start_idx}..{start_idx + len(batch) - 1} ({len(batch)} modules)."
    )

    for idx, mp in enumerate(batch, start=start_idx + 1):
        rel = os.path.relpath(mp, root_dir)
        crc, _, cerr, _ = run_cmd_safe([sys.executable, "-m", "py_compile", mp], root_dir, timeout_sec=10)
        if crc != 0:
            err_ln = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{idx:02d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        rc, out_s, err_s, timed_out = run_cmd_safe([sys.executable, mp], root_dir, timeout_sec=20)
        if timed_out:
            logs.append(f"[{idx:02d} {rel}] TIMEOUT_20S (stayed open past 20s window).")
        else:
            out_tail = " | ".join(out_s.strip().splitlines()[-2:])
            err_tail = " | ".join(err_s.strip().splitlines()[-2:])
            entry = f"[{idx:02d} {rel}] rc={rc}"
            if out_tail:
                entry += f" | {out_tail}"
            if rc != 0 and err_tail:
                entry += f" | err: {err_tail}"
            logs.append(entry)


def main():
    ap = argparse.ArgumentParser(description="Clean first-20 fix, vault audit & modules 41..60 runner")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--start-index", type=int, default=40)
    ap.add_argument("--count", type=int, default=20)
    args = ap.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    logs = [f"[START] Local={now_local()} | UTC={now_utc()} | StartIdx={args.start_index} | Count={args.count}"]
    summarize_prior_reports(root_dir, logs)
    repair_first20_and_daemons(root_dir, logs)
    inspect_vault_skip_reasons(root_dir, logs)
    run_mods_41_to_60(root_dir, args.start_index, args.count, logs)

    report_out = os.path.join(rep_dir, "SovereignCore_Clean_41_60_Report.md")
    md = ["# SovereignCore Clean Fix, Vault Audit & Modules 41-60 Report", "", "## Log", ""] + [f"- {x}" for x in logs]
    open(report_out, "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
    print(f"[REPORT] Wrote {report_out}")


if __name__ == "__main__":
    main()
