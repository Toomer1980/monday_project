import base64
import os

# Build a single self-contained, pure-ASCII PowerShell 5.1 script (`SovereignCore_SelfContained_Repair_And_Batch21_40.ps1`)
# that creates `C:\Users\toome\Downloads` if needed, writes both Python modules directly under
# `C:\Users\toome\Desktop\SovereignCore\Modules\`, and executes:
#   1) First-20 repairs (`pronode_proposal_gen.py`, `block10_treasury_engine.py`, and safe guards for
#      `aura49_custom_renderer.py`, `create_stripe_fast_tiers.py`, `funnel_dashboard_engine.py`)
#      plus vault filter inspection into `reports\First20_Repair_And_Vault_Audit.md`
#   2) Modules 21..40 execution into `reports\SovereignCore_Mods_21_40_Report.md`
# Pure ASCII only (zero non-ASCII characters anywhere) for PowerShell 5.1 reliability.

combined_py = r'''import argparse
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


def fix_pronode_proposal_gen(root_dir, logs):
    p = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if not os.path.exists(p):
        logs.append("[PROPOSAL_GEN] Not found; skipped.")
        return
    src = open(p, "r", encoding="utf-8-sig", errors="ignore").read()
    lines = [ln for ln in src.splitlines() if "from fpdf.enums import XPos, YPos" not in ln]
    joined = "\n".join(lines)
    joined = re.sub(
        r"\bnew_x\s*=\s*XPos\.[A-Z_]+\s*,\s*new_y\s*=\s*YPos\.[A-Z_]+",
        "new_x=10, new_y=10",
        joined,
    )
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
        compile(joined, p, "exec")
        open(p, "w", encoding="utf-8", newline="\n").write(joined)
        logs.append("[PROPOSAL_GEN] Patched XPos/YPos/fpdf.enums and compiled cleanly.")
    except SyntaxError as exc:
        logs.append(f"[PROPOSAL_GEN] SyntaxError ({exc}); leaving existing file untouched.")


def patch_first20_guards(root_dir, logs):
    b10 = os.path.join(root_dir, "Modules", "block10_treasury_engine.py")
    if os.path.exists(b10):
        s = open(b10, "r", encoding="utf-8-sig", errors="ignore").read()
        if "charges_fees_usd" in s and 'get("charges_fees_usd"' not in s and "get('charges_fees_usd'" not in s:
            s2 = s.replace('["charges_fees_usd"]', '.get("charges_fees_usd", 0.0)').replace(
                "['charges_fees_usd']", ".get('charges_fees_usd', 0.0)"
            )
            try:
                compile(s2, b10, "exec")
                open(b10, "w", encoding="utf-8", newline="\n").write(s2)
                logs.append("[BLOCK10_TREASURY] Added safe .get('charges_fees_usd', 0.0) fallback.")
            except SyntaxError as exc:
                logs.append(f"[BLOCK10_TREASURY] Skipped patch ({exc}).")
        else:
            logs.append("[BLOCK10_TREASURY] Already guarded or not directly indexed.")

    for rel in (
        "Modules/aura49_custom_renderer.py",
        "Modules/create_stripe_fast_tiers.py",
        "Modules/funnel_dashboard_engine.py",
    ):
        fp = os.path.join(root_dir, rel)
        if not os.path.exists(fp):
            logs.append(f"[{rel}] Not found; skipped.")
            continue
        raw = open(fp, "r", encoding="utf-8-sig", errors="ignore").read()
        try:
            compile(raw, fp, "exec")
        except SyntaxError as exc:
            logs.append(f"[{rel}] SyntaxError ({exc}).")
            continue
        proc = subprocess.run([sys.executable, fp], cwd=root_dir, capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            logs.append(f"[{rel}] Runs cleanly (rc=0).")
        else:
            last_err = ((proc.stderr or "").strip().splitlines() or ["nonzero exit"])[-1]
            logs.append(f"[{rel}] rc={proc.returncode} | {last_err}")


def inspect_vault_publisher_and_json(root_dir, logs):
    pub_py = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    up_json = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")

    if os.path.exists(up_json):
        try:
            st = json.load(open(up_json, "r", encoding="utf-8-sig", errors="ignore"))
            up_files = list((st.get("uploaded_files") or {}).keys()) if isinstance(st, dict) else []
            unlisted = st.get("unlisted_old_ids") if isinstance(st, dict) else []
            logs.append(f"[UPLOAD JSON] uploaded_files={len(up_files)} | unlisted_old_ids={len(unlisted or [])}")
        except Exception as exc:
            logs.append(f"[UPLOAD JSON] Parse error: {exc}")

    if os.path.exists(pub_py):
        psrc = open(pub_py, "r", encoding="utf-8-sig", errors="ignore").read()
        matched = []
        for idx, ln in enumerate(psrc.splitlines(), start=1):
            low = ln.lower()
            if any(
                k in low
                for k in (
                    "uploaded_files",
                    "vault",
                    "short",
                    "full",
                    "already uploaded",
                    "glob",
                    "endswith",
                    "progress",
                )
            ):
                matched.append(f"L{idx}: {ln.strip()}")
        logs.append(f"[VAULT FILTER LINES] Matched {len(matched)} line(s) in auto_publish_vault_queue.py.")
        for m in matched[:12]:
            logs.append(f"  {m}")


def run_mods_batch(root_dir, start_idx, count, logs):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[MODS 21-40] Modules directory missing.")
        return

    skip_names = {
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

    slice_mods = all_mods[start_idx : start_idx + count]
    logs.append(
        f"[MODS 21-40] Eligible={len(all_mods)} | Indices={start_idx}..{start_idx + len(slice_mods) - 1} "
        f"({len(slice_mods)} module(s))."
    )

    for offset, mp in enumerate(slice_mods, start=start_idx + 1):
        rel = os.path.relpath(mp, root_dir)
        chk = subprocess.run(
            [sys.executable, "-m", "py_compile", mp],
            cwd=root_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        if chk.returncode != 0:
            err_ln = ((chk.stderr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[{offset:02d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        proc = subprocess.run(
            [sys.executable, mp],
            cwd=root_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        out_tail = " | ".join((proc.stdout or "").strip().splitlines()[-2:])
        err_tail = " | ".join((proc.stderr or "").strip().splitlines()[-2:])
        row = f"[{offset:02d} {rel}] rc={proc.returncode}"
        if out_tail:
            row += f" | {out_tail}"
        if proc.returncode != 0 and err_tail:
            row += f" | err: {err_tail}"
        logs.append(row)


def main():
    ap = argparse.ArgumentParser(description="Self-contained first-20 repair, vault audit & modules 21..40 runner")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--start-index", type=int, default=20)
    ap.add_argument("--count", type=int, default=20)
    args = ap.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    first20_logs = [f"[START] Local={now_local()} | UTC={now_utc()}"]
    fix_pronode_proposal_gen(root_dir, first20_logs)
    patch_first20_guards(root_dir, first20_logs)
    inspect_vault_publisher_and_json(root_dir, first20_logs)

    r1 = os.path.join(rep_dir, "First20_Repair_And_Vault_Audit.md")
    m1 = ["# First-20 Repair & Vault Queue Audit", "", "## Log", ""] + [f"- {x}" for x in first20_logs]
    open(r1, "w", encoding="utf-8", newline="\n").write("\n".join(m1) + "\n")
    print(f"[REPORT 1] {r1}")

    batch_logs = [f"[START] Local={now_local()} | UTC={now_utc()} | StartIdx={args.start_index} | Count={args.count}"]
    run_mods_batch(root_dir, args.start_index, args.count, batch_logs)

    r2 = os.path.join(rep_dir, "SovereignCore_Mods_21_40_Report.md")
    m2 = ["# SovereignCore Modules 21-40 Execution Report", "", "## Log", ""] + [f"- {x}" for x in batch_logs]
    open(r2, "w", encoding="utf-8", newline="\n").write("\n".join(m2) + "\n")
    print(f"[REPORT 2] {r2}")


if __name__ == "__main__":
    main()
'''

compile(combined_py, "Modules\\sovereign_self_contained_suite.py", "exec")
b64_raw = base64.b64encode(combined_py.encode("utf-8")).decode("ascii")
chunks = [b64_raw[i:i+96] for i in range(0, len(b64_raw), 96)]
b64_expr = " +\r\n    ".join(f'"{c}"' for c in chunks)

ps_script = (
    "# Self-contained pure-ASCII PowerShell 5.1 runner (creates Downloads if missing, runs repair + mods 21..40)\r\n"
    "$ErrorActionPreference = 'Continue'\r\n"
    "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12\r\n"
    "$DownloadsDir = Join-Path $env:USERPROFILE 'Downloads'\r\n"
    "$Root = 'C:\\Users\\toome\\Desktop\\SovereignCore'\r\n"
    "$ModDir = Join-Path $Root 'Modules'\r\n"
    "$RepDir = Join-Path $Root 'reports'\r\n"
    "New-Item -ItemType Directory -Path $DownloadsDir, $Root, $ModDir, $RepDir -Force | Out-Null\r\n"
    "Set-Location $Root\r\n"
    "$env:OPENBLAS_NUM_THREADS = '1'\r\n"
    "$env:OMP_NUM_THREADS = '1'\r\n"
    "$env:RCLONE_BIND = '0.0.0.0'\r\n"
    "$b64 = " + b64_expr + "\r\n"
    "$pyTarget = Join-Path $ModDir 'sovereign_self_contained_suite.py'\r\n"
    "[System.IO.File]::WriteAllBytes($pyTarget, [System.Convert]::FromBase64String($b64))\r\n"
    "python $pyTarget --root $Root --start-index 20 --count 20\r\n"
    "if (Get-Command rclone -ErrorAction SilentlyContinue) {\r\n"
    "    try { rclone copy $RepDir 'gdrive:Oracle_Audit_2026/reports' --update --bind 0.0.0.0 | Out-Null } catch {}\r\n"
    "}\r\n"
    "Write-Host '[DONE] Check reports\\First20_Repair_And_Vault_Audit.md and reports\\SovereignCore_Mods_21_40_Report.md'\r\n"
)

assert all(ord(c) < 128 for c in ps_script)
out_ps1 = "SovereignCore_SelfContained_Repair_And_Batch21_40.ps1"
with open(out_ps1, "wb") as f:
    f.write(ps_script.encode("ascii"))
print(f"BUILT_OK: {out_ps1} ({os.path.getsize(out_ps1)} bytes)")