import argparse
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys


def stamp_local():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def stamp_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def has_fpdf_enums():
    try:
        return importlib.util.find_spec("fpdf.enums") is not None
    except Exception:
        return False


def fix_first20_modules(root_dir, logs):
    # 1. Repair pronode_proposal_gen.py based on installed fpdf version
    prop_py = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if os.path.exists(prop_py):
        with open(prop_py, "r", encoding="utf-8-sig", errors="ignore") as f:
            raw = f.read()

        if has_fpdf_enums():
            # fpdf2 >= 2.5.2 is installed: keep XPos/YPos and ensure import exists
            txt = raw
            if ("XPos." in txt or "YPos." in txt) and "from fpdf.enums import" not in txt:
                txt = "from fpdf.enums import XPos, YPos\n" + txt
            mode = "fpdf2 (kept XPos/YPos enums)"
        else:
            # Legacy PyFPDF 1.7.x: strip fpdf.enums import and convert new_x/new_y to ln=1
            lines = [ln for ln in raw.splitlines() if "from fpdf.enums import" not in ln]
            txt = "\n".join(lines)
            txt = re.sub(
                r"\bnew_x\s*=\s*XPos\.[A-Z_]+\s*,\s*new_y\s*=\s*YPos\.[A-Z_]+",
                "ln=1",
                txt,
            )
            txt = re.sub(r"\bnew_x\s*=\s*10\s*,\s*new_y\s*=\s*10", "ln=1", txt)
            txt = re.sub(r"\bnew_x\s*=\s*XPos\.[A-Z_]+", "ln=1", txt)
            txt = re.sub(r"\bnew_y\s*=\s*YPos\.[A-Z_]+", "ln=1", txt)
            mode = "legacy fpdf (converted XPos/YPos to ln=1)"

        if not txt.endswith("\n"):
            txt += "\n"

        try:
            compile(txt, prop_py, "exec")
            with open(prop_py, "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)
            logs.append(f"[REPAIR pronode_proposal_gen.py] Patched ({mode}) and compiled cleanly.")
        except SyntaxError as exc:
            logs.append(f"[REPAIR pronode_proposal_gen.py] SyntaxError left untouched: {exc}")
    else:
        logs.append("[REPAIR pronode_proposal_gen.py] File not found.")

    # 2. Repair block10_treasury_engine.py KeyError on charges_fees_usd (reads only)
    b10_py = os.path.join(root_dir, "Modules", "block10_treasury_engine.py")
    if os.path.exists(b10_py):
        with open(b10_py, "r", encoding="utf-8-sig", errors="ignore") as f:
            src = f.read()

        if "charges_fees_usd" in src:
            # Negative lookahead skips assignment targets (=, +=, -=, etc.)
            read_pat = re.compile(
                r'\[\s*(["\'])charges_fees_usd\1\s*\](?!\s*(?:=(?!=)|[+\-*/%&|^]=))'
            )
            patched_lines = []
            for ln in src.splitlines():
                if re.match(r"^\s*del\b", ln):
                    patched_lines.append(ln)
                else:
                    patched_lines.append(read_pat.sub('.get("charges_fees_usd", 0.0)', ln))
            patched = "\n".join(patched_lines) + "\n"

            try:
                compile(patched, b10_py, "exec")
                with open(b10_py, "w", encoding="utf-8", newline="\n") as f:
                    f.write(patched)
                logs.append(
                    "[REPAIR block10_treasury_engine.py] Added safe .get fallback for read lookups of charges_fees_usd."
                )
            except SyntaxError as exc:
                logs.append(f"[REPAIR block10_treasury_engine.py] Skipped patch: {exc}")
        else:
            logs.append("[REPAIR block10_treasury_engine.py] charges_fees_usd key not directly indexed.")
    else:
        logs.append("[REPAIR block10_treasury_engine.py] File not found.")


def audit_vault_and_upload_state(root_dir, logs):
    up_path   = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")
    pub_path  = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    full_dir  = os.path.join(root_dir, "Content_Vault_4D_Full")
    short_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")

    full_cnt  = len(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else 0
    short_cnt = len(glob.glob(os.path.join(short_dir, "*.mp4"))) if os.path.isdir(short_dir) else 0
    logs.append(f"[VAULT DISK] Full MP4s={full_cnt} | Shorts MP4s={short_cnt}")

    if os.path.exists(up_path):
        try:
            with open(up_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                st = json.load(f)
            if isinstance(st, dict):
                up_keys  = list((st.get("uploaded_files") or {}).keys())
                unlisted = st.get("unlisted_old_ids") or []
                logs.append(
                    f"[UPLOAD JSON] uploaded_files={len(up_keys)} | unlisted_old_ids={len(unlisted)}"
                )
            else:
                logs.append(f"[UPLOAD JSON] Non-dict JSON type={type(st).__name__}")
        except Exception as exc:
            logs.append(f"[UPLOAD JSON] Parse warning: {exc}")
    else:
        logs.append("[UPLOAD JSON] youtube_ultra_4d5d_uploads.json not found.")

    if os.path.exists(pub_path):
        with open(pub_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            psrc = f.read().splitlines()
        hits = []
        keywords = ("uploaded_files", "already uploaded", "vault", "short", "full", "glob", "endswith")
        for i, ln in enumerate(psrc, start=1):
            low = ln.lower()
            if any(k in low for k in keywords):
                hits.append(f"L{i}: {ln.strip()}")
        logs.append(f"[VAULT QUEUE FILTERS] {len(hits)} relevant line(s) in auto_publish_vault_queue.py.")
        for h in hits[:10]:
            logs.append(f"  {h}")


def execute_module_slice(root_dir, start_idx, count, timeout_sec, logs):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[BATCH 21-40] Modules directory missing.")
        return

    skip_files = {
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
        p for p in sorted(glob.glob(os.path.join(mod_dir, "*.py")))
        if not os.path.basename(p).startswith("__")
        and os.path.basename(p) not in skip_files
    ]
    batch = eligible[start_idx : start_idx + count]
    slice_desc = f"{start_idx}..{start_idx + len(batch) - 1}" if batch else "empty"
    logs.append(
        f"[BATCH 21-40] Eligible={len(eligible)} | Slice={slice_desc} ({len(batch)} modules) | Timeout={timeout_sec}s."
    )

    for idx, mp in enumerate(batch, start=start_idx + 1):
        rel = os.path.relpath(mp, root_dir)
        chk = subprocess.run(
            [sys.executable, "-m", "py_compile", mp],
            cwd=root_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if chk.returncode != 0:
            err_msg = ((chk.stderr or "").strip().splitlines() or ["compile failure"])[-1]
            logs.append(f"[{idx:02d} {rel}] COMPILE_ERR -> {err_msg}")
            continue

        try:
            proc = subprocess.run(
                [sys.executable, mp],
                cwd=root_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired:
            logs.append(f"[{idx:02d} {rel}] TIMEOUT after {timeout_sec}s")
            continue

        out_tail = " | ".join((proc.stdout or "").strip().splitlines()[-2:])
        err_tail = " | ".join((proc.stderr or "").strip().splitlines()[-2:])
        entry = f"[{idx:02d} {rel}] rc={proc.returncode}"
        if out_tail:
            entry += f" | {out_tail}"
        if proc.returncode != 0 and err_tail:
            entry += f" | err: {err_tail}"
        logs.append(entry)


def main():
    ap = argparse.ArgumentParser(description="Repair first-20 modules, audit vault, and run modules 21..40")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--start-index", type=int, default=20)
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    logs = [
        f"[START] Local={stamp_local()} | UTC={stamp_utc()} | StartIdx={args.start_index} | Count={args.count}"
    ]
    fix_first20_modules(root_dir, logs)
    audit_vault_and_upload_state(root_dir, logs)
    execute_module_slice(root_dir, args.start_index, args.count, args.timeout, logs)

    report_path = os.path.join(rep_dir, "SovereignCore_Batch21_40_Clean_Report.md")
    md_out = [
        "# SovereignCore Batch 21-40 & First-20 Repair Report",
        "",
        "## Log",
        "",
    ] + [f"- {x}" for x in logs]
    with open(report_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md_out) + "\n")
    print(f"[REPORT] Wrote {report_path}")


if __name__ == "__main__":
    main()