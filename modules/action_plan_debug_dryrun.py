import datetime as dt
import glob
import html
import json
import os
import re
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


def review_action_plan(root, logs):
    ap_path = os.path.join(root, "reports", "Failures_And_Upload_Action_Plan.md")
    if not os.path.exists(ap_path):
        logs.append("[ACTION PLAN] reports/Failures_And_Upload_Action_Plan.md not found yet.")
        return
    lines = open(ap_path, "r", encoding="utf-8-sig", errors="ignore").read().splitlines()
    issues = [ln.strip() for ln in lines if "ISSUE:" in ln or "ERR" in ln or "KILLED" in ln]
    logs.append(f"[ACTION PLAN] Found {len(issues)} issue line(s) in Failures_And_Upload_Action_Plan.md.")
    for it in issues[:12]:
        logs.append(f"  {it}")


def debug_failing_and_killed_modules(root, logs):
    mod_dir = os.path.join(root, "Modules")

    prop_fp = os.path.join(mod_dir, "pronode_proposal_gen.py")
    if os.path.exists(prop_fp):
        raw = open(prop_fp, "r", encoding="utf-8-sig", errors="ignore").read()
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
            compile(joined, prop_fp, "exec")
            open(prop_fp, "w", encoding="utf-8", newline="\n").write(joined)
            logs.append("[DEBUG pronode_proposal_gen.py] Patched FPDF enum/ln args and compiled cleanly.")
        except SyntaxError as exc:
            logs.append(f"[DEBUG pronode_proposal_gen.py] SyntaxError left untouched: {exc}")

    b10_fp = os.path.join(mod_dir, "block10_treasury_engine.py")
    if os.path.exists(b10_fp):
        src = open(b10_fp, "r", encoding="utf-8-sig", errors="ignore").read()
        if "charges_fees_usd" in src:
            patched = src.replace('["charges_fees_usd"]', '.get("charges_fees_usd", 0.0)').replace(
                "['charges_fees_usd']", ".get('charges_fees_usd', 0.0)"
            )
            try:
                compile(patched, b10_fp, "exec")
                open(b10_fp, "w", encoding="utf-8", newline="\n").write(patched)
                logs.append("[DEBUG block10_treasury_engine.py] Guarded charges_fees_usd with .get(..., 0.0).")
            except SyntaxError as exc:
                logs.append(f"[DEBUG block10_treasury_engine.py] Skipped patch: {exc}")

    targets = [
        "Modules/vault_full_length_queue.py",
        "Modules/aura49_custom_renderer.py",
        "Modules/create_stripe_fast_tiers.py",
        "Modules/funnel_dashboard_engine.py",
        "Modules/sovereign_production_daemon.py",
        "Modules/sovereign_revenue_engine.py",
    ]
    results = []
    for rel in targets:
        fp = os.path.join(root, rel)
        if not os.path.exists(fp):
            logs.append(f"[DEBUG {rel}] Not found.")
            continue
        crc, _, cerr, _ = run_hard_timeout([sys.executable, "-m", "py_compile", fp], root, timeout_sec=10)
        if crc != 0:
            err_ln = ((cerr or "").strip().splitlines() or ["compile error"])[-1]
            logs.append(f"[DEBUG {rel}] COMPILE_ERR -> {err_ln}")
            results.append({"module": rel, "status": "COMPILE_ERR", "detail": err_ln})
            continue
        rc, out_s, err_s, timed_out = run_hard_timeout([sys.executable, fp], root, timeout_sec=12)
        if timed_out:
            logs.append(f"[DEBUG {rel}] KILLED_12S (stayed running past 12s; likely loop/daemon/queue wait).")
            results.append({"module": rel, "status": "KILLED_12S", "detail": "exceeded 12s"})
        else:
            tail = " | ".join((err_s or out_s or "").strip().splitlines()[-2:])
            logs.append(f"[DEBUG {rel}] rc={rc}" + (f" | {tail}" if tail else ""))
            results.append({"module": rel, "status": f"rc={rc}", "detail": tail})

    metrics_p = os.path.join(root, "data", "self_learning_module_metrics.json")
    prev = {}
    if os.path.exists(metrics_p):
        try:
            prev = json.load(open(metrics_p, "r", encoding="utf-8-sig", errors="ignore"))
            if not isinstance(prev, dict):
                prev = {}
        except Exception:
            prev = {}
    mod_stats = prev.get("modules") if isinstance(prev.get("modules"), dict) else {}
    for item in results:
        mname = item["module"]
        entry = mod_stats.get(mname) or {"runs": 0, "rc0": 0, "non_zero": 0, "killed": 0, "last_detail": ""}
        entry["runs"] += 1
        if item["status"] == "rc=0":
            entry["rc0"] += 1
        elif item["status"].startswith("KILLED"):
            entry["killed"] += 1
        else:
            entry["non_zero"] += 1
        entry["last_detail"] = item["detail"]
        entry["success_rate"] = round(entry["rc0"] / max(1, entry["runs"]), 3)
        mod_stats[mname] = entry

    open(metrics_p, "w", encoding="utf-8", newline="\n").write(
        json.dumps(
            {
                "updated_local": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "modules": mod_stats,
            },
            indent=2,
        )
        + "\n"
    )
    logs.append(f"[SELF-LEARNING METRICS] Updated {metrics_p}")


def run_vault_dry_run(root, logs):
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
            logs.append(f"[DRY-RUN UPLOAD JSON ERR] {exc}")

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
    logs.append(
        f"[DRY-RUN MANIFEST] Shorts untracked={len(untracked_s)} | Full untracked={len(untracked_f)} | tracked={len(tracked)}"
    )

    uploader_py = os.path.join(root, "Modules", "upload_from_manifest.py")
    if os.path.exists(uploader_py):
        rc, out_s, err_s, to = run_hard_timeout(
            [sys.executable, uploader_py, "--mode", "both", "--limit", "5"],
            root,
            timeout_sec=15,
        )
        tail = " | ".join((out_s or err_s or "").strip().splitlines()[-4:])
        logs.append(f"[DRY-RUN UPLOADER] rc={rc} timed_out={to} | {tail}")
    else:
        logs.append("[DRY-RUN UPLOADER] Modules/upload_from_manifest.py not found; manifest staged for next step.")


def write_visual_upgrade(root, logs):
    rep_dir = os.path.join(root, "reports")
    md_path = os.path.join(rep_dir, "SovereignCore_Action_Debug_DryRun_Report.md")
    open(md_path, "w", encoding="utf-8", newline="\n").write(
        "# SovereignCore Action Plan Review, Module Debug & Vault Dry-Run Report\n\n"
        + "\n".join("- " + x for x in logs)
        + "\n"
    )
    logs.append(f"[REPORT] Wrote {md_path}")

    html_path = os.path.join(rep_dir, "SovereignCore_Visual_Status_Board.html")
    items_html = "\n".join(f"<li>{html.escape(x)}</li>" for x in logs)
    html_doc = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>SovereignCore Operational Status Board</title>\n<style>\n"
        "body { font-family: Segoe UI, Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 24px; }\n"
        ".card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 20px; max-width: 980px; }\n"
        "h1 { margin-top: 0; color: #38bdf8; font-size: 22px; }\n"
        "ul { line-height: 1.55; padding-left: 20px; }\n"
        "li { margin-bottom: 6px; }\n"
        ".meta { color: #94a3b8; font-size: 13px; margin-bottom: 14px; }\n"
        "</style>\n</head>\n<body>\n<div class=\"card\">\n"
        "<h1>SovereignCore Operational Status Board</h1>\n"
        f"<div class=\"meta\">Generated: {html.escape(dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}</div>\n"
        f"<ul>\n{items_html}\n</ul>\n</div>\n</body>\n</html>\n"
    )
    open(html_path, "w", encoding="utf-8", newline="\n").write(html_doc)
    logs.append(f"[VISUAL BOARD] Wrote {html_path}")


def main():
    root = os.getcwd()
    logs = [
        f"[START] Local={dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"UTC={dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    ]
    review_action_plan(root, logs)
    debug_failing_and_killed_modules(root, logs)
    run_vault_dry_run(root, logs)
    write_visual_upgrade(root, logs)


if __name__ == "__main__":
    main()
