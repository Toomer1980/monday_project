import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import urllib.request


def local_now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def utc_now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def inspect_upload_json_and_vault(root_dir, logs):
    state_path = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")
    full_dir = os.path.join(root_dir, "Content_Vault_4D_Full")
    short_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")

    full_files = sorted(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else []
    short_files = sorted(glob.glob(os.path.join(short_dir, "*.mp4"))) if os.path.isdir(short_dir) else []

    if not os.path.exists(state_path):
        logs.append("[UPLOAD JSON] File missing at data/youtube_ultra_4d5d_uploads.json.")
    else:
        size_b = os.path.getsize(state_path)
        try:
            raw = json.load(open(state_path, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(raw, dict):
                keys = list(raw.keys())
                up_map = raw.get("uploaded_files")
                up_list = raw.get("uploaded")
                sample_keys = list(up_map.keys())[:5] if isinstance(up_map, dict) else []
                list_count = len(up_list) if isinstance(up_list, list) else 0
                map_count = len(up_map) if isinstance(up_map, dict) else 0
                logs.append(
                    f"[UPLOAD JSON] type=dict | bytes={size_b} | top_keys={keys} | "
                    f"uploaded_files_count={map_count} | uploaded_list_count={list_count}"
                )
                if sample_keys:
                    logs.append(f"[UPLOAD JSON SAMPLE] {', '.join(sample_keys)}")
            elif isinstance(raw, list):
                sample_items = [str(x) for x in raw[:5]]
                logs.append(f"[UPLOAD JSON] type=list | bytes={size_b} | len={len(raw)} | sample={sample_items}")
            else:
                logs.append(f"[UPLOAD JSON] type={type(raw).__name__} | bytes={size_b}")
        except Exception as exc:
            logs.append(f"[UPLOAD JSON ERROR] Failed parsing JSON ({size_b} bytes): {exc}")

    logs.append(f"[VAULT FILES] Content_Vault_4D_Full={len(full_files)} MP4(s) | Content_Vault_4D_Shorts={len(short_files)} MP4(s)")
    if short_files:
        logs.append("[VAULT SHORTS SAMPLE] " + ", ".join(os.path.basename(x) for x in short_files[:3]))
    if full_files:
        logs.append("[VAULT FULL SAMPLE] " + ", ".join(os.path.basename(x) for x in full_files[:3]))


def check_intricate_report(root_dir, logs):
    rep_file = os.path.join(root_dir, "reports", "SovereignCore_Intricate_Report.md")
    if not os.path.exists(rep_file):
        logs.append("[INTRICATE REPORT] reports/SovereignCore_Intricate_Report.md not found yet.")
        return
    txt = open(rep_file, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
    non_zero = [ln for ln in txt if "rc=" in ln and "rc=0" not in ln]
    logs.append(f"[INTRICATE REPORT] Found {len(txt)} line(s) | Non-zero rc entries={len(non_zero)}")
    for item in non_zero[:6]:
        logs.append(f"[INTRICATE NON-ZERO] {item}")


def run_next_20_modules(root_dir, logs, max_mods=20):
    mod_dir = os.path.join(root_dir, "Modules")
    if not os.path.isdir(mod_dir):
        logs.append("[NEXT-20 MODULES] Modules directory not found.")
        return

    skip_names = {
        "sovereign_next20_suite.py",
        "sovereign_intricate_suite.py",
        "sovereign_clean_runner.py",
        "zero_click_omega_runner.py",
        "b2b_client_acquisition_engine.py",
    }

    candidates = []
    for p in sorted(glob.glob(os.path.join(mod_dir, "*.py"))):
        bname = os.path.basename(p)
        if bname.startswith("__") or bname in skip_names:
            continue
        candidates.append(p)

    selected = candidates[:max_mods]
    logs.append(f"[NEXT-20 MODULES] Total candidate modules={len(candidates)} | Executing up to {len(selected)}.")

    for idx, mp in enumerate(selected, start=1):
        rel = os.path.relpath(mp, root_dir)
        # First check syntax with py_compile so broken files are flagged cleanly
        chk = subprocess.run([sys.executable, "-m", "py_compile", mp], cwd=root_dir, capture_output=True, text=True, check=False)
        if chk.returncode != 0:
            err_ln = ((chk.stderr or "").strip().splitlines() or ["syntax/compile error"])[-1]
            logs.append(f"[{idx:02d}/{len(selected):02d} {rel}] COMPILE_ERR -> {err_ln}")
            continue

        proc = subprocess.run([sys.executable, mp], cwd=root_dir, capture_output=True, text=True, check=False)
        out_tail = " | ".join((proc.stdout or "").strip().splitlines()[-2:])
        err_tail = " | ".join((proc.stderr or "").strip().splitlines()[-2:])
        line = f"[{idx:02d}/{len(selected):02d} {rel}] rc={proc.returncode}"
        if out_tail:
            line += f" | {out_tail}"
        if proc.returncode != 0 and err_tail:
            line += f" | err: {err_tail}"
        logs.append(line)


def probe_and_snapshot(root_dir, logs):
    for ep in ("/store", "/api/exec-telemetry", "/api/live-pulse"):
        sc = 0
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000" + ep, timeout=3) as r:
                sc = r.getcode()
        except Exception:
            sc = 0
        logs.append(f"[PROBE 127.0.0.1:8000{ep}] HTTP {sc}")

    snap_root = os.path.join(root_dir, "backups", "next20_snapshots")
    os.makedirs(snap_root, exist_ok=True)
    snap_dir = os.path.join(snap_root, "snap_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(snap_dir, exist_ok=True)
    items = []
    for rel in (".env", "config/merch_catalog.json", "config/public_url.txt", "data/youtube_ultra_4d5d_uploads.json"):
        src = os.path.join(root_dir, rel)
        if os.path.exists(src):
            flat = rel.replace("/", "_").replace("\\", "_")
            dst = os.path.join(snap_dir, flat)
            shutil.copy2(src, dst)
            h16 = hashlib.sha256(open(dst, "rb").read()).hexdigest()[:16]
            items.append({"rel": rel, "stored": flat, "sha256_16": h16})
    json.dump({"local": local_now(), "utc": utc_now(), "files": items}, open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8"), indent=2)
    snaps = sorted(glob.glob(os.path.join(snap_root, "snap_*")))
    for old_s in snaps[:-5]:
        shutil.rmtree(old_s, ignore_errors=True)
    logs.append(f"[SNAPSHOT] Archived {len(items)} file(s) in {os.path.basename(snap_dir)} (kept newest 5).")


def main():
    ap = argparse.ArgumentParser(description="Next-20 module audit and upload JSON inspector")
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--max-modules", type=int, default=20)
    args = ap.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    logs = [f"[START] Local={local_now()} | UTC={utc_now()} | MaxModules={args.max_modules}"]
    inspect_upload_json_and_vault(root_dir, logs)
    check_intricate_report(root_dir, logs)
    run_next_20_modules(root_dir, logs, max_mods=args.max_modules)
    probe_and_snapshot(root_dir, logs)

    report_path = os.path.join(rep_dir, "SovereignCore_Next20_Audit_Report.md")
    md_lines = ["# SovereignCore Next-20 Modules & Upload Audit Report", "", "## Log", ""] + [f"- {x}" for x in logs]
    open(report_path, "w", encoding="utf-8", newline="\n").write("\n".join(md_lines) + "\n")
    print(f"[REPORT] Wrote {report_path}")


if __name__ == "__main__":
    main()
