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


def review_mods_21_40_report(root_dir, logs):
    r_path = os.path.join(root_dir, "reports", "SovereignCore_Mods_21_40_Report.md")
    if not os.path.exists(r_path):
        logs.append("[MODS 21-40 REPORT] Not found on disk yet.")
        return
    lines = open(r_path, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
    mod_lines = [ln for ln in lines if ln.startswith("- [") and "rc=" in ln]
    ok_cnt = sum(1 for ln in mod_lines if "rc=0" in ln)
    fail_cnt = len(mod_lines) - ok_cnt
    logs.append(f"[MODS 21-40 REPORT] Total logged={len(mod_lines)} | rc=0: {ok_cnt} | non-zero/err: {fail_cnt}")
    for fl in [x for x in mod_lines if "rc=0" not in x][:6]:
        logs.append(f"  FAIL_ITEM: {fl}")


def fix_first20_modules(root_dir, logs):
    # 1. pronode_proposal_gen.py
    prop_py = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if os.path.exists(prop_py):
        raw = open(prop_py, "r", encoding="utf-8-sig", errors="ignore").read()
        lines = [ln for ln in raw.splitlines() if "from fpdf.enums import XPos, YPos" not in ln]
        txt = "\n".join(lines)
        txt = re.sub(r"\bnew_x\s*=\s*XPos\.[A-Z_]+\s*,\s*new_y\s*=\s*YPos\.[A-Z_]+", "new_x=10, new_y=10", txt)
        txt = (
            txt.replace("XPos.LMARGIN", "10")
            .replace("XPos.LEFT", "10")
            .replace("YPos.NEXT", "10")
            .replace("YPos.DOWN", "10")
            .replace("ln=True", "new_x=10, new_y=10")
        )
        if not txt.endswith("\n"):
            txt += "\n"
        try:
            compile(txt, prop_py, "exec")
            open(prop_py, "w", encoding="utf-8", newline="\n").write(txt)
            logs.append("[FIX pronode_proposal_gen.py] Patched and compiled cleanly.")
        except SyntaxError as exc:
            logs.append(f"[FIX pronode_proposal_gen.py] SyntaxError ({exc}); left untouched.")
    else:
        logs.append("[FIX pronode_proposal_gen.py] File missing.")

    # 2. block10_treasury_engine.py
    b10_py = os.path.join(root_dir, "Modules", "block10_treasury_engine.py")
    if os.path.exists(b10_py):
        src = open(b10_py, "r", encoding="utf-8-sig", errors="ignore").read()
        if "charges_fees_usd" in src:
            patched = src.replace('["charges_fees_usd"]', '.get("charges_fees_usd", 0.0)').replace(
                "['charges_fees_usd']", ".get('charges_fees_usd', 0.0)"
            )
            try:
                compile(patched, b10_py, "exec")
                open(b10_py, "w", encoding="utf-8", newline="\n").write(patched)
                logs.append("[FIX block10_treasury_engine.py] Added safe .get fallback for charges_fees_usd.")
            except SyntaxError as exc:
                logs.append(f"[FIX block10_treasury_engine.py] Skipped patch ({exc}).")
        else:
            logs.append("[FIX block10_treasury_engine.py] Key not directly indexed.")
    else:
        logs.append("[FIX block10_treasury_engine.py] File missing.")

    # 3. Inspect remaining first-20 modules that had IndexError
    for rel in (
        "Modules/aura49_custom_renderer.py",
        "Modules/create_stripe_fast_tiers.py",
        "Modules/funnel_dashboard_engine.py",
    ):
        fp = os.path.join(root_dir, rel)
        if not os.path.exists(fp):
            logs.append(f"[CHECK {rel}] Missing.")
            continue
        chk = subprocess.run([sys.executable, "-m", "py_compile", fp], cwd=root_dir, capture_output=True, text=True, check=False)
        if chk.returncode != 0:
            logs.append(f"[CHECK {rel}] COMPILE_ERR -> {((chk.stderr or '').strip().splitlines() or ['err'])[-1]}")
            continue
        p = subprocess.run([sys.executable, fp], cwd=root_dir, capture_output=True, text=True, check=False)
        tail = ((p.stderr or p.stdout or "").strip().splitlines() or ["no output"])[-1]
        logs.append(f"[CHECK {rel}] rc={p.returncode} | {tail}")


def inspect_vault_queue(root_dir, logs):
    pub_py = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    up_json = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")
    full_dir = os.path.join(root_dir, "Content_Vault_4D_Full")
    short_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")

    full_cnt = len(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else 0
    short_cnt = len(glob.glob(os.path.join(short_dir, "*.mp4"))) if os.path.isdir(short_dir) else 0
    logs.append(f"[VAULT DISK] Full={full_cnt} MP4(s) | Shorts={short_cnt} MP4(s)")

    if os.path.exists(up_json):
        try:
            data = json.load(open(up_json, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(data, dict):
                up_f = list((data.get("uploaded_files") or {}).keys())
                unlisted = data.get("unlisted_old_ids") or []
                logs.append(f"[UPLOAD JSON] uploaded_files={len(up_f)} | unlisted_old_ids={len(unlisted)}")
        except Exception as exc:
            logs.append(f"[UPLOAD JSON] Parse error: {exc}")

    if os.path.exists(pub_py):
        plines = open(pub_py, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
        matches = []
        for idx, ln in enumerate(plines, start=1):
            low = ln.lower()
            if any(k in low for k in ("uploaded_files", "already uploaded", "vault", "short", "full", "glob", "endswith", "progress")):
                matches.append(f"L{idx}: {ln.strip()}")
        logs.append(f"[VAULT FILTER LINES] Matched {len(matches)} line(s) in auto_publish_vault_queue.py.")
        for m in matches[:12]:
            logs.append(f"  {m}")


def run_mods_slice(root_dir, start_idx, count, logs):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[MODS 41-60] Modules folder missing.")
        return

    skip_set = {
        "sovereign_repair_vault_mods41_60.py",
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
        if not os.path.basename(p).startswith("__") and os.path.basename(p) not in skip_set
    ]
    batch = eligible[start_idx : start_idx + count]
    logs.append(
        f"[MODS 41-60] Eligible={len(eligible)} | Slice={start_idx}..{start_idx + len(batch) - 1} ({len(batch)} modules)."
    )

    for offset, mp in enumerate(batch, start=start_idx + 1):
        rel = os.path.relpath(mp, root_dir)
        chk = subprocess.run([sys.executable, "-m", "py_compile", mp], cwd=root_dir, capture_output=True, text=True, check=False)
        if chk.returncode != 0:
            err_ln = ((chk.stderr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{offset:02d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        proc = subprocess.run([sys.executable, mp], cwd=root_dir, capture_output=True, text=True, check=False)
        out_tail = " | ".join((proc.stdout or "").strip().splitlines()[-2:])
        err_tail = " | ".join((proc.stderr or "").strip().splitlines()[-2:])
        row = f"[{offset:02d} {rel}] rc={proc.returncode}"
        if out_tail:
            row += f" | {out_tail}"
        if proc.returncode != 0 and err_tail:
            row += f" | err: {err_tail}"
        logs.append(row)


def main():
    ap = argparse.ArgumentParser(description="Review 21-40, fix first-20, audit vault, and run modules 41..60")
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
    review_mods_21_40_report(root_dir, logs)
    fix_first20_modules(root_dir, logs)
    inspect_vault_queue(root_dir, logs)
    run_mods_slice(root_dir, args.start_index, args.count, logs)

    out_md = os.path.join(rep_dir, "SovereignCore_Repair_Vault_Mods41_60_Report.md")
    md_lines = ["# SovereignCore First-20 Repair, Vault Audit & Modules 41-60 Report", "", "## Log", ""] + [f"- {x}" for x in logs]
    open(out_md, "w", encoding="utf-8", newline="\n").write("\n".join(md_lines) + "\n")
    print(f"[REPORT] Wrote {out_md}")


if __name__ == "__main__":
    main()
