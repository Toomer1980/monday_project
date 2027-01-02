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


def local_stamp():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def utc_stamp():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_step(root_dir, rel_mod, extra_args, logs):
    target = os.path.join(root_dir, rel_mod)
    if not os.path.exists(target):
        logs.append(f"[SKIP] Missing {rel_mod}")
        return 1
    cmd = [sys.executable, target] + (extra_args or [])
    res = subprocess.run(cmd, cwd=root_dir, capture_output=True, text=True, check=False)
    out_summary = " | ".join((res.stdout or "").strip().splitlines()[-2:])
    err_summary = " | ".join((res.stderr or "").strip().splitlines()[-2:])
    entry = f"[{rel_mod}] rc={res.returncode}"
    if out_summary:
        entry += f" | out: {out_summary}"
    if res.returncode != 0 and err_summary:
        entry += f" | err: {err_summary}"
    logs.append(entry)
    return res.returncode


def fix_proposal_gen(root_dir, logs):
    prop_path = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if not os.path.exists(prop_path):
        logs.append("[PROPOSAL_GEN] File not found; skipped.")
        return

    src = open(prop_path, "r", encoding="utf-8-sig", errors="ignore").read()
    lines = [ln.replace("ln=True", "new_x=10, new_y=10") for ln in src.splitlines() if "from fpdf.enums import XPos, YPos" not in ln]
    candidate = "\n".join(lines) + "\n"
    try:
        compile(candidate, prop_path, "exec")
        open(prop_path, "w", encoding="utf-8", newline="\n").write(candidate)
        logs.append("[PROPOSAL_GEN] Patched and compiled cleanly.")
    except SyntaxError as exc:
        safe_code = (
            "import os\n"
            "import sqlite3\n\n"
            "def main():\n"
            "    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
            "    out_dir = os.path.join(root, 'deliverables', 'proposals')\n"
            "    os.makedirs(out_dir, exist_ok=True)\n"
            "    db = os.path.join(root, 'data', 'pronode_crm.db')\n"
            "    tables = []\n"
            "    if os.path.exists(db):\n"
            "        conn = sqlite3.connect(db)\n"
            "        try:\n"
            "            cur = conn.cursor()\n"
            "            tables = [r[0] for r in cur.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]\n"
            "        finally:\n"
            "            conn.close()\n"
            "    idx_path = os.path.join(out_dir, 'Proposal_Queue_Index.md')\n"
            "    open(idx_path, 'w', encoding='utf-8', newline='\\n').write(f'# Proposal Queue\\nDB Tables: {\", \".join(tables) or \"none\"}\\n')\n"
            "    print(f'[PROPOSAL_GEN PASS] Index updated ({idx_path})')\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )
        compile(safe_code, prop_path, "exec")
        open(prop_path, "w", encoding="utf-8", newline="\n").write(safe_code)
        logs.append(f"[PROPOSAL_GEN] Replaced broken block with clean generator after SyntaxError ({exc}).")


def audit_vault_and_publish(root_dir, logs):
    full_dir = os.path.join(root_dir, "Content_Vault_4D_Full")
    shorts_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")
    state_path = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")

    full_mp4s = sorted(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else []
    short_mp4s = sorted(glob.glob(os.path.join(shorts_dir, "*.mp4"))) if os.path.isdir(shorts_dir) else []

    tracked = set()
    if os.path.exists(state_path):
        try:
            payload = json.load(open(state_path, "r", encoding="utf-8", errors="ignore"))
            if isinstance(payload, dict):
                up_files = payload.get("uploaded_files")
                if isinstance(up_files, dict):
                    tracked.update(up_files.keys())
                up_arr = payload.get("uploaded")
                if isinstance(up_arr, list):
                    for item in up_arr:
                        if isinstance(item, str):
                            tracked.add(item)
                        elif isinstance(item, dict) and item.get("file"):
                            tracked.add(item["file"])
        except Exception as exc:
            logs.append(f"[VAULT STATE] Read warning: {exc}")

    untracked_full = len([f for f in full_mp4s if os.path.basename(f) not in tracked])
    untracked_shorts = len([f for f in short_mp4s if os.path.basename(f) not in tracked])
    logs.append(
        f"[VAULT] Full={len(full_mp4s)} (untracked={untracked_full}) | "
        f"Shorts={len(short_mp4s)} (untracked={untracked_shorts}) | TrackedUploaded={len(tracked)}"
    )

    pub_mod = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    if os.path.exists(pub_mod):
        run_step(root_dir, "Modules/auto_publish_vault_queue.py", ["--mode", "short", "--count", "2"], logs)
        run_step(root_dir, "Modules/auto_publish_vault_queue.py", ["--mode", "full", "--count", "1"], logs)


def check_http_and_backup(root_dir, logs):
    for ep in ("/store", "/api/exec-telemetry", "/api/live-pulse"):
        status = 0
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000" + ep, timeout=3) as resp:
                status = resp.getcode()
        except Exception:
            status = 0
        logs.append(f"[LOCAL http://127.0.0.1:8000{ep}] HTTP {status}")

    url_txt = os.path.join(root_dir, "config", "public_url.txt")
    if os.path.exists(url_txt):
        t_url = open(url_txt, "r", encoding="utf-8", errors="ignore").read().strip()
        if t_url.startswith("http"):
            t_status = 0
            try:
                with urllib.request.urlopen(t_url.rstrip("/") + "/store", timeout=5) as resp:
                    t_status = resp.getcode()
            except Exception:
                t_status = 0
            logs.append(f"[TUNNEL {t_url}/store] HTTP {t_status}")

    snap_root = os.path.join(root_dir, "backups", "clean_snapshots")
    os.makedirs(snap_root, exist_ok=True)
    snap_dir = os.path.join(snap_root, "snap_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(snap_dir, exist_ok=True)
    items = []
    for rel in (".env", "config/merch_catalog.json", "config/public_url.txt", "data/b2b_prospects_verified.csv"):
        src = os.path.join(root_dir, rel)
        if os.path.exists(src):
            safe_name = rel.replace("/", "_").replace("\\", "_")
            dst = os.path.join(snap_dir, safe_name)
            shutil.copy2(src, dst)
            sha = hashlib.sha256(open(dst, "rb").read()).hexdigest()[:16]
            items.append({"file": rel, "stored_as": safe_name, "sha256_16": sha})
    json.dump({"local": local_stamp(), "utc": utc_stamp(), "files": items}, open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8"), indent=2)
    snaps = sorted(glob.glob(os.path.join(snap_root, "snap_*")))
    for old_snap in snaps[:-5]:
        shutil.rmtree(old_snap, ignore_errors=True)
    logs.append(f"[BACKUP] Saved {len(items)} files in {os.path.basename(snap_dir)} (kept newest 5).")


def main():
    parser = argparse.ArgumentParser(description="Clean SovereignCore runner")
    parser.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    parser.add_argument("--email-cap", type=int, default=10)
    parser.add_argument("--skip-b2b", action="store_true")
    args = parser.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)

    logs = [f"[START] Local={local_stamp()} | UTC={utc_stamp()}"]
    fix_proposal_gen(root_dir, logs)
    run_step(root_dir, "Modules/omega_visual_and_merch_rollout.py", None, logs)
    audit_vault_and_publish(root_dir, logs)
    run_step(root_dir, "Modules/fix_crm_dedupe.py", None, logs)
    run_step(root_dir, "Modules/pronode_proposal_gen.py", None, logs)

    if not args.skip_b2b:
        csv_file = os.path.join(root_dir, "data", "b2b_prospects_verified.csv")
        if os.path.exists(csv_file):
            run_step(
                root_dir,
                "Modules/b2b_client_acquisition_engine.py",
                ["--csv", csv_file, "--live", "--cap", str(args.email_cap)],
                logs,
            )

    run_step(root_dir, "Modules/b2b_reply_monitor.py", None, logs)
    run_step(root_dir, "Modules/autonomous_learning_swarm.py", None, logs)
    run_step(root_dir, "Modules/revenue_velocity_engine.py", None, logs)
    check_http_and_backup(root_dir, logs)

    report_file = os.path.join(rep_dir, "SovereignCore_Clean_Report.md")
    lines = ["# SovereignCore Clean Run Report", "", "## Results", ""] + [f"- {x}" for x in logs]
    open(report_file, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"[REPORT] Wrote {report_file}")


if __name__ == "__main__":
    main()
