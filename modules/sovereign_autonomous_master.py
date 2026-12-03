import ctypes
import json
import os
import py_compile
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PROGRESS_JSON = os.path.join(ROOT, "data", "sovereign_mission_progress.json")
PROGRESS_MD = os.path.join(ROOT, "reports", "MISSION_PROGRESS_HUD.md")
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"
MEM_DB = os.path.join(ROOT, "data", "monday_entity_memory.db")


def acquire_mutex():
    if os.name != "nt":
        return True
    m = ctypes.windll.kernel32.CreateMutexW(None, False, "Global\\SovereignCore_MasterAutoLoop_v1")
    if ctypes.windll.kernel32.GetLastError() == 183:
        return None
    return m


def safe_patch_file(fp, transform_fn):
    if not os.path.exists(fp):
        return "missing"
    orig = open(fp, encoding="utf-8-sig", errors="replace").read()
    updated = transform_fn(orig)
    if updated == orig:
        return "already_ok"
    bak = fp + ".auto_repair.bak"
    if not os.path.exists(bak):
        shutil.copy2(fp, bak)
    tmp = fp + ".tmp_compile"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(updated)
    try:
        py_compile.compile(tmp, doraise=True)
        os.replace(tmp, fp)
        return "patched"
    except Exception as ex:
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"rollback:{str(ex)[:90]}"


def repair_stripe_and_ops():
    results = {}

    def _fix_checkout(src):
        if "stripe.checkout.Session.create" not in src:
            return src
        if '"tax_code"' not in src and '"product_data": {"name":' in src:
            src = src.replace(
                '"product_data": {"name":',
                '"product_data": {"tax_code": "txcd_10000000", "name":',
                1,
            )
        if "managed_payments" not in src:
            if '"metadata":' in src and "Session.create(**kwargs)" in src:
                src = src.replace(
                    '"metadata":',
                    '"managed_payments": {"enabled": False}, "metadata":',
                    1,
                )
            elif "stripe.checkout.Session.create(" in src:
                src = src.replace(
                    "stripe.checkout.Session.create(",
                    'stripe.checkout.Session.create(managed_payments={"enabled": False}, ',
                    1,
                )
        return src

    for rel in (
        os.path.join("modules", "revenue_streams_hub.py"),
        os.path.join("modules", "local_100stream_hub.py"),
        "cloud_gateway.py",
    ):
        results[rel] = safe_patch_file(os.path.join(ROOT, rel), _fix_checkout)

    def _fix_ops_v8(src):
        src = src.replace("bal = stripe.Balance.retrieve()", "bal = stripe.Balance.retrieve().to_dict()")
        src = src.replace(
            "sessions = stripe.checkout.Session.list(limit=25)",
            "sessions = stripe.checkout.Session.list(limit=25).to_dict()",
        )
        return src

    ops_rel = os.path.join("modules", "monday_sovereign_ops.py")
    results[ops_rel] = safe_patch_file(os.path.join(ROOT, ops_rel), _fix_ops_v8)
    return results


def restart_port_8010_silent():
    if os.name == "nt":
        ps = (
            "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'revenue_streams_hub\\.py|local_100stream_hub\\.py' } | "
            "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=CREATE_NO_WINDOW, timeout=10)
        time.sleep(0.5)
    hub_script = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
    if os.path.exists(hub_script):
        log_fp = os.path.join(ROOT, "logs", "revenue_streams_hub.log")
        os.makedirs(os.path.dirname(log_fp), exist_ok=True)
        lf = open(log_fp, "a", encoding="utf-8", errors="replace")
        subprocess.Popen(
            [sys.executable, hub_script],
            cwd=ROOT,
            stdout=lf,
            stderr=subprocess.STDOUT,
            creationflags=CREATE_NO_WINDOW,
        )
        time.sleep(2.5)


def check_local_services():
    urls = {
        "ollama_11434": "http://127.0.0.1:11434/api/tags",
        "sovereign_daemon_8000": "http://127.0.0.1:8000/api/health",
        "monday_holo_8008": "http://127.0.0.1:8008/api/entity/status",
        "revenue_hub_8010": "http://127.0.0.1:8010/api/streams/status",
    }
    out = {}
    for k, u in urls.items():
        try:
            r = requests.get(u, timeout=3.0)
            out[k] = r.status_code == 200
        except Exception:
            out[k] = False
    return out


def verify_live_checkout():
    try:
        r = requests.post(
            "http://127.0.0.1:8010/api/streams/checkout",
            json={"sku": "monday_saas_solo", "email": "Toomer1980@gmail.com"},
            timeout=20,
        )
        j = r.json()
        sid = str(j.get("session_id") or "")
        return {
            "ok": bool(j.get("ok")) and sid.startswith("cs_live_"),
            "http": r.status_code,
            "mode": j.get("mode"),
            "session_prefix": sid[:16] if sid else None,
            "error": j.get("error"),
        }
    except Exception as ex:
        return {"ok": False, "http": 0, "error": str(ex)[:180]}


def run_sub_script(rel_path, timeout_s=60):
    fp = os.path.join(ROOT, rel_path)
    if not os.path.exists(fp):
        return {"ok": False, "reason": "missing"}
    try:
        r = subprocess.run(
            [sys.executable, fp],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            creationflags=CREATE_NO_WINDOW,
        )
        return {"ok": r.returncode == 0, "rc": r.returncode, "tail": (r.stdout or r.stderr or "").strip()[-300:]}
    except Exception as ex:
        return {"ok": False, "reason": str(ex)[:140]}


def wake_render_gateway():
    for path in ("/api/streams/status", "/catalog"):
        url = RENDER_BASE + path
        try:
            r = requests.get(url, timeout=45.0)
            if r.status_code == 200:
                return {"online": True, "url": url, "http": r.status_code}
        except Exception as ex:
            last_err = str(ex)[:120]
    return {"online": False, "url": RENDER_BASE + "/catalog", "error": last_err}


def ensure_vault_thumbnails():
    vault_dir = os.path.join(ROOT, "Content_Vault_52Weeks")
    thumb_dir = os.path.join(vault_dir, "thumbnails")
    os.makedirs(thumb_dir, exist_ok=True)
    valid_mp4s, corrupt_mp4s, thumbs = [], [], []
    if os.path.isdir(vault_dir):
        for fn in sorted(os.listdir(vault_dir)):
            if not fn.lower().endswith(".mp4"):
                continue
            fp = os.path.join(vault_dir, fn)
            mb = round(os.path.getsize(fp) / (1024 * 1024), 2)
            if mb < 0.5:
                corrupt_mp4s.append({"file": fn, "mb": mb})
            else:
                valid_mp4s.append({"file": fn, "mb": mb})

    # Generate high-contrast 1280x720 4D geometric thumbnails via Pillow for any valid MP4 missing one
    try:
        from PIL import Image, ImageDraw
        for item in valid_mp4s:
            stem = os.path.splitext(item["file"])[0]
            out_png = os.path.join(thumb_dir, f"{stem}_THUMB.png")
            if not os.path.exists(out_png):
                img = Image.new("RGB", (1280, 720), (4, 10, 24))
                d = ImageDraw.Draw(img)
                for r in range(80, 420, 45):
                    d.ellipse((640 - r, 360 - r, 640 + r, 360 + r), outline=(14, 116, 144), width=2)
                d.rectangle((430, 150, 850, 570), outline=(56, 189, 248), width=4)
                d.rectangle((500, 220, 780, 500), outline=(52, 211, 153), width=3)
                for a, b in (((430, 150), (500, 220)), ((850, 150), (780, 220)), ((430, 570), (500, 500)), ((850, 570), (780, 500))):
                    d.line([a, b], fill=(125, 211, 252), width=3)
                d.rectangle((60, 580, 1220, 675), fill=(7, 25, 45), outline=(52, 211, 153), width=3)
                title = stem.replace("_", " ").upper()
                d.text((90, 610), f"ORACLE SYSTEMS 4D/5D // {title}", fill=(226, 241, 255))
                img.save(out_png, "PNG")
            thumbs.append(os.path.relpath(out_png, ROOT))
    except Exception:
        pass

    return {"valid_mp4s": len(valid_mp4s), "corrupt_mp4s": corrupt_mp4s, "thumbnails_ready": len(thumbs)}


def check_gmail_and_youtube():
    gmail_ok = os.path.exists(os.path.join(ROOT, "config", "gmail_token.json"))
    yt_tok = os.path.exists(os.path.join(ROOT, "config", "youtube_token.json"))
    yt_check = run_sub_script(os.path.join("modules", "verify_youtube_oauth.py"), timeout_s=15) if yt_tok else {"ok": False}
    return {"gmail_oauth_443_ready": gmail_ok, "youtube_token_exists": yt_tok, "youtube_verify_tail": yt_check.get("tail", "")[:180]}


def compute_progress(services, checkout, ops_run, assim_run, render, vault, auth):
    svc_up = sum(1 for v in services.values() if v)
    subsystems = [
        {"name": "Local AI Core (M.O.N.D.A.Y. v5.3 + Ollama)", "pct": 100 if (services["ollama_11434"] and services["monday_holo_8008"]) else 50},
        {"name": "Silent Self-Healing Watchdog & Master Loop", "pct": 100 if svc_up == 4 else int(svc_up * 25)},
        {"name": "Stripe LIVE Checkout & Managed Payments Fix", "pct": 100 if checkout.get("ok") else 65},
        {"name": "Live Business Ledger & CRM Reconciliation", "pct": 100 if ops_run.get("ok") else 70},
        {"name": "Corporate Assimilation (LocalAI_Core + Catalog)", "pct": 100 if assim_run.get("ok") else 50},
        {"name": "Render 24/7 Public Storefront Gateway", "pct": 100 if render.get("online") else 60},
        {"name": "B2B Outreach Engine (HTTPS Gmail 443 + Motionvillee)", "pct": 90 if auth["gmail_oauth_443_ready"] else 50},
        {"name": "4D/5D Content Vault & YouTube Pipeline", "pct": 65 if (vault["valid_mp4s"] >= 4 and vault["thumbnails_ready"] >= 4) else 35},
    ]
    overall = round(sum(s["pct"] for s in subsystems) / len(subsystems), 1)
    completed_count = sum(1 for s in subsystems if s["pct"] >= 95)
    upcoming = []
    if not checkout.get("ok"):
        upcoming.append("Turn off Stripe Managed Payments default or verify tax_code on port 8010")
    if not render.get("online"):
        upcoming.append("Verify Render deployment logs for sovereigncore-gateway.onrender.com")
    if vault["corrupt_mp4s"]:
        upcoming.append(f"Rebuild corrupt 0MB render: {[x['file'] for x in vault['corrupt_mp4s']]}")
    upcoming.append("Fire live B2B Batch #1 via HTTPS Gmail 443 + closing reply to Motionvillee (hello@motionvillee.com)")
    upcoming.append("Re-authenticate YouTube OAuth on primary channel UCa-c8zShp_fB8o36nG2zolA & upload Week 1-5 with new thumbnails")
    return {
        "overall_pct": overall,
        "completed_subsystems_pct": round((completed_count / len(subsystems)) * 100.0, 1),
        "completed_count": completed_count,
        "total_subsystems": len(subsystems),
        "subsystems": subsystems,
        "upcoming": upcoming,
    }


def sync_progress_to_monday(payload):
    if not os.path.exists(MEM_DB):
        return
    now_utc = payload["ts_utc"]
    prog = payload["progress"]
    summary = (
        f"Overall {prog['overall_pct']}% complete ({prog['completed_count']}/{prog['total_subsystems']} subsystems >=95%). "
        f"Stripe LIVE Checkout: {'PASS' if payload['stripe_live_checkout']['ok'] else 'CHECK'}. "
        f"Render Gateway: {'ONLINE' if payload['render_gateway']['online'] else 'SLEEPING'}. "
        f"Next: {prog['upcoming'][0] if prog['upcoming'] else 'Scale outreach'}."
    )
    try:
        with sqlite3.connect(MEM_DB) as con:
            con.execute("CREATE TABLE IF NOT EXISTS user_profile (field TEXT PRIMARY KEY, value TEXT NOT NULL, updated_utc TEXT NOT NULL)")
            con.execute(
                "INSERT INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?) "
                "ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc",
                ("mission_progress_live", summary[:400], now_utc),
            )
    except Exception:
        pass


def main():
    once = "--once" in sys.argv
    if not once:
        mtx = acquire_mutex()
        if mtx is None:
            sys.exit(0)

    repairs = repair_stripe_and_ops()
    if any(v == "patched" for v in repairs.values()):
        restart_port_8010_silent()

    # Ensure watchdog runs one healing pass first
    run_sub_script(os.path.join("modules", "monday_watchdog.py"), timeout_s=20)
    time.sleep(1.5)

    services = check_local_services()
    if not services["revenue_hub_8010"]:
        restart_port_8010_silent()
        services = check_local_services()

    assim_run = run_sub_script(os.path.join("modules", "assimilate_corporate_core.py"), timeout_s=45)
    ops_run = run_sub_script(os.path.join("modules", "monday_sovereign_ops.py"), timeout_s=45)
    checkout = verify_live_checkout()
    render = wake_render_gateway()
    vault = ensure_vault_thumbnails()
    auth = check_gmail_and_youtube()
    progress = compute_progress(services, checkout, ops_run, assim_run, render, vault, auth)

    payload = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "repairs": repairs,
        "services": services,
        "stripe_live_checkout": checkout,
        "assimilation": assim_run,
        "sovereign_ops": ops_run,
        "render_gateway": render,
        "content_vault": vault,
        "auth": auth,
        "progress": progress,
    }
    os.makedirs(os.path.dirname(PROGRESS_JSON), exist_ok=True)
    with open(PROGRESS_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=2)

    lines = [
        "# ORACLE SYSTEMS LLC // LIVE MISSION PROGRESS HUD",
        f"Updated UTC: `{payload['ts_utc']}`",
        f"**Overall Completion:** `{progress['overall_pct']}%` | **Fully Completed Subsystems:** `{progress['completed_count']}/{progress['total_subsystems']} ({progress['completed_subsystems_pct']}%)`",
        "",
        "## Subsystem Completion Breakdown",
    ]
    for s in progress["subsystems"]:
        lines.append(f"- **{s['pct']:3d}%** — {s['name']}")
    lines += ["", "## Upcoming Priority Queue"]
    for u in progress["upcoming"]:
        lines.append(f"- {u}")
    os.makedirs(os.path.dirname(PROGRESS_MD), exist_ok=True)
    with open(PROGRESS_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    sync_progress_to_monday(payload)

    print("\n============================================================")
    print(f" ORACLE SYSTEMS LLC // AUTONOMOUS MASTER HUD  [{progress['overall_pct']}% DONE]")
    print("============================================================")
    for s in progress["subsystems"]:
        bar_n = int(s["pct"] // 10)
        bar = "#" * bar_n + "-" * (10 - bar_n)
        print(f" [{bar}] {s['pct']:3d}%  {s['name']}")
    print("------------------------------------------------------------")
    print(f" Stripe LIVE Checkout : {checkout}")
    print(f" Render Cloud Gateway : {render}")
    print(f" Content Vault        : {vault}")
    print("------------------------------------------------------------")
    print(" UPCOMING QUEUE:")
    for idx, u in enumerate(progress["upcoming"], 1):
        print(f"   {idx}. {u}")
    print("============================================================\n")


if __name__ == "__main__":
    main()