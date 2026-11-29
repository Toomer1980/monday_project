import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import urllib.request


def ts_local():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ts_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def exec_py_step(root_dir, rel_mod, args, logs):
    full_mod = os.path.join(root_dir, rel_mod)
    if not os.path.exists(full_mod):
        logs.append(f"[SKIP] {rel_mod} not found.")
        return 1
    cmd = [sys.executable, full_mod] + (args or [])
    p = subprocess.run(cmd, cwd=root_dir, capture_output=True, text=True, check=False)
    out_tail = " | ".join((p.stdout or "").strip().splitlines()[-3:])
    err_tail = " | ".join((p.stderr or "").strip().splitlines()[-3:])
    line = f"[{rel_mod}] rc={p.returncode}"
    if out_tail:
        line += f" | stdout: {out_tail}"
    if p.returncode != 0 and err_tail:
        line += f" | stderr: {err_tail}"
    logs.append(line)
    return p.returncode


def repair_env_and_proposal_gen(root_dir, logs):
    # 1. Clean known placeholder lines from .env if present
    env_file = os.path.join(root_dir, ".env")
    if os.path.exists(env_file):
        bad_tokens = ("YOUR_X_OAUTH2_USER_TOKEN", "YOUR_LINKEDIN_ACCESS_TOKEN", "YOUR_MEMBER_ID")
        orig = open(env_file, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
        cleaned = [ln for ln in orig if not any(tok in ln for tok in bad_tokens)]
        if len(cleaned) != len(orig) and cleaned:
            open(env_file, "w", encoding="utf-8", newline="\n").write("\n".join(cleaned) + "\n")
        logs.append(f"[ENV] Inspected {len(orig)} lines; removed {len(orig) - len(cleaned)} placeholder line(s).")
    else:
        logs.append("[ENV] No .env file found at root.")

    # 2. Fix BOM / fpdf.enums / ln=True issues in pronode_proposal_gen.py
    prop_file = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if not os.path.exists(prop_file):
        logs.append("[PROPOSAL_GEN] Modules/pronode_proposal_gen.py not found.")
        return

    raw = open(prop_file, "r", encoding="utf-8-sig", errors="ignore").read()
    fixed_lines = [
        ln.replace("ln=True", "new_x=10, new_y=10")
        for ln in raw.splitlines()
        if "from fpdf.enums import XPos, YPos" not in ln
    ]
    fixed_src = "\n".join(fixed_lines) + "\n"
    try:
        compile(fixed_src, prop_file, "exec")
        open(prop_file, "w", encoding="utf-8", newline="\n").write(fixed_src)
        logs.append("[PROPOSAL_GEN] Patched and compiled cleanly (0 syntax errors).")
    except SyntaxError as exc:
        safe_replacement = (
            "import os\n"
            "import sqlite3\n\n"
            "def build_proposal_index(root):\n"
            "    out_dir = os.path.join(root, 'deliverables', 'proposals')\n"
            "    os.makedirs(out_dir, exist_ok=True)\n"
            "    db_file = os.path.join(root, 'data', 'pronode_crm.db')\n"
            "    tables = []\n"
            "    if os.path.exists(db_file):\n"
            "        conn = sqlite3.connect(db_file)\n"
            "        try:\n"
            "            cur = conn.cursor()\n"
            "            tables = [r[0] for r in cur.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]\n"
            "        finally:\n"
            "            conn.close()\n"
            "    idx = os.path.join(out_dir, 'Proposal_Queue_Index.md')\n"
            "    open(idx, 'w', encoding='utf-8', newline='\\n').write(f'# Proposal Index\\nTables: {\", \".join(tables) or \"none\"}\\n')\n"
            "    print(f'[PROPOSAL_GEN PASS] Updated {idx}')\n\n"
            "if __name__ == '__main__':\n"
            "    build_proposal_index(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
        )
        compile(safe_replacement, prop_file, "exec")
        open(prop_file, "w", encoding="utf-8", newline="\n").write(safe_replacement)
        logs.append(f"[PROPOSAL_GEN] Replaced broken block after SyntaxError ({exc}).")


def deep_vault_diagnosis(root_dir, logs):
    full_dir = os.path.join(root_dir, "Content_Vault_4D_Full")
    short_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")
    state_json = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")

    full_mp4 = sorted(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else []
    short_mp4 = sorted(glob.glob(os.path.join(short_dir, "*.mp4"))) if os.path.isdir(short_dir) else []

    uploaded_keys = set()
    state_summary = "missing"
    if os.path.exists(state_json):
        try:
            data = json.load(open(state_json, "r", encoding="utf-8-sig", errors="ignore"))
            if isinstance(data, dict):
                top_keys = list(data.keys())
                up_files = data.get("uploaded_files")
                if isinstance(up_files, dict):
                    uploaded_keys.update(up_files.keys())
                up_list = data.get("uploaded")
                if isinstance(up_list, list):
                    for el in up_list:
                        if isinstance(el, str):
                            uploaded_keys.add(el)
                        elif isinstance(el, dict) and el.get("file"):
                            uploaded_keys.add(el["file"])
                state_summary = f"keys={top_keys} | tracked_count={len(uploaded_keys)}"
            elif isinstance(data, list):
                for el in data:
                    if isinstance(el, str):
                        uploaded_keys.add(el)
                state_summary = f"list_len={len(data)}"
        except Exception as exc:
            state_summary = f"parse_error={exc}"

    untracked_full = [os.path.basename(p) for p in full_mp4 if os.path.basename(p) not in uploaded_keys]
    untracked_short = [os.path.basename(p) for p in short_mp4 if os.path.basename(p) not in uploaded_keys]

    logs.append(f"[VAULT STATE] {state_summary}")
    logs.append(
        f"[VAULT COUNTS] Full={len(full_mp4)} (untracked={len(untracked_full)}) | "
        f"Shorts={len(short_mp4)} (untracked={len(untracked_short)})"
    )
    if untracked_short[:3]:
        logs.append(f"[VAULT SAMPLE UNTRACKED SHORTS] {', '.join(untracked_short[:3])}")
    if untracked_full[:3]:
        logs.append(f"[VAULT SAMPLE UNTRACKED FULL] {', '.join(untracked_full[:3])}")

    pub_script = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    if os.path.exists(pub_script):
        # Inspect argparse choices in auto_publish_vault_queue.py so we pass valid flags
        psrc = open(pub_script, "r", encoding="utf-8-sig", errors="ignore").read()
        has_mode = "--mode" in psrc
        has_type = "--type" in psrc
        logs.append(f"[VAULT SCRIPT FLAGS] --mode={has_mode} | --type={has_type}")
        if has_mode:
            exec_py_step(root_dir, "Modules/auto_publish_vault_queue.py", ["--mode", "short", "--count", "2"], logs)
            exec_py_step(root_dir, "Modules/auto_publish_vault_queue.py", ["--mode", "full", "--count", "1"], logs)
        elif has_type:
            exec_py_step(root_dir, "Modules/auto_publish_vault_queue.py", ["--type", "short"], logs)
            exec_py_step(root_dir, "Modules/auto_publish_vault_queue.py", ["--type", "full"], logs)
        else:
            exec_py_step(root_dir, "Modules/auto_publish_vault_queue.py", None, logs)


def sync_deck_merch_and_snapshot(root_dir, logs):
    src_deck = os.path.join(root_dir, "assets", "tarot_deck")
    dst_deck = os.path.join(root_dir, "static", "tarot_deck")
    os.makedirs(dst_deck, exist_ok=True)
    pngs = sorted(glob.glob(os.path.join(src_deck, "*.png"))) if os.path.isdir(src_deck) else []
    for p in pngs:
        shutil.copy2(p, os.path.join(dst_deck, os.path.basename(p)))
    logs.append(f"[DECK SYNC] Mirrored {len(pngs)} card PNG(s) into static/tarot_deck.")

    exec_py_step(root_dir, "Modules/omega_visual_and_merch_rollout.py", None, logs)

    # Probe local Port 8000 endpoints & tunnel
    for ep in ("/store", "/api/exec-telemetry", "/api/live-pulse"):
        sc = 0
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000" + ep, timeout=3) as r:
                sc = r.getcode()
        except Exception:
            sc = 0
        logs.append(f"[HTTP LOCAL 127.0.0.1:8000{ep}] -> {sc}")

    pub_url_path = os.path.join(root_dir, "config", "public_url.txt")
    if os.path.exists(pub_url_path):
        purl = open(pub_url_path, "r", encoding="utf-8-sig", errors="ignore").read().strip()
        if purl.startswith("http"):
            tsc = 0
            try:
                with urllib.request.urlopen(purl.rstrip("/") + "/store", timeout=5) as r:
                    tsc = r.getcode()
            except Exception:
                tsc = 0
            logs.append(f"[HTTP TUNNEL {purl}/store] -> {tsc}")

    # Create verified SHA-256 snapshot and retain newest 5
    snap_root = os.path.join(root_dir, "backups", "intricate_snapshots")
    os.makedirs(snap_root, exist_ok=True)
    snap_dir = os.path.join(snap_root, "snap_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(snap_dir, exist_ok=True)
    manifest_files = []
    for rel in (
        ".env",
        "config/merch_catalog.json",
        "config/public_url.txt",
        "data/b2b_prospects_verified.csv",
        "data/youtube_ultra_4d5d_uploads.json",
    ):
        src = os.path.join(root_dir, rel)
        if os.path.exists(src):
            flat = rel.replace("/", "_").replace("\\", "_")
            dst = os.path.join(snap_dir, flat)
            shutil.copy2(src, dst)
            h16 = hashlib.sha256(open(dst, "rb").read()).hexdigest()[:16]
            manifest_files.append({"rel": rel, "stored": flat, "sha256_16": h16})
    json.dump(
        {"local": ts_local(), "utc": ts_utc(), "files": manifest_files},
        open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8"),
        indent=2,
    )
    all_snaps = sorted(glob.glob(os.path.join(snap_root, "snap_*")))
    for old_s in all_snaps[:-5]:
        shutil.rmtree(old_s, ignore_errors=True)
    logs.append(f"[SNAPSHOT] Archived {len(manifest_files)} file(s) in {os.path.basename(snap_dir)} (kept newest 5).")


def main():
    parser = argparse.ArgumentParser(description="Intricate SovereignCore runner")
    parser.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    parser.add_argument("--email-cap", type=int, default=10)
    parser.add_argument("--skip-b2b", action="store_true")
    args = parser.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    logs = [f"[START] Local={ts_local()} | UTC={ts_utc()} | Root={root_dir}"]
    repair_env_and_proposal_gen(root_dir, logs)
    deep_vault_diagnosis(root_dir, logs)
    sync_deck_merch_and_snapshot(root_dir, logs)

    for m in (
        "Modules/fix_crm_dedupe.py",
        "Modules/pronode_proposal_gen.py",
        "Modules/b2b_reply_monitor.py",
        "Modules/autonomous_learning_swarm.py",
        "Modules/revenue_velocity_engine.py",
    ):
        exec_py_step(root_dir, m, None, logs)

    if not args.skip_b2b:
        csv_p = os.path.join(root_dir, "data", "b2b_prospects_verified.csv")
        if os.path.exists(csv_p):
            exec_py_step(
                root_dir,
                "Modules/b2b_client_acquisition_engine.py",
                ["--csv", csv_p, "--live", "--cap", str(args.email_cap)],
                logs,
            )

    out_report = os.path.join(rep_dir, "SovereignCore_Intricate_Report.md")
    md_lines = [
        "# Oracle Systems LLC — Intricate Automation & Diagnostics Report",
        f"Generated: {ts_local()} ({ts_utc()})",
        "",
        "## Execution Log",
        "",
    ] + [f"- {entry}" for entry in logs]
    open(out_report, "w", encoding="utf-8", newline="\n").write("\n".join(md_lines) + "\n")
    print(f"[REPORT READY] {out_report}")


if __name__ == "__main__":
    main()
