import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_PATH = os.path.join(ROOT, "reports", "soak_test_latest.json")
RESULTS = {}
FAILS = 0
WARNS = 0


def record(name, status, detail):
    global FAILS, WARNS
    RESULTS[name] = {"status": status, "detail": detail}
    print(f"[{status:4s}] {name} :: {detail}")
    if status == "FAIL":
        FAILS += 1
    elif status == "WARN":
        WARNS += 1


def main():
    print("============================================================")
    print(" SOVEREIGNCORE 100-STREAM PRE-JAN-22 AUTONOMOUS SOAK TEST")
    print(f" UTC: {datetime.now(timezone.utc).isoformat()}")
    print("============================================================\n")

    # 1. Local Core Services + Port 8000->8010 Proxy
    endpoints = [
        ("Ollama_11434", "http://127.0.0.1:11434/api/tags"),
        ("SovereignDaemon_8000", "http://127.0.0.1:8000/api/health"),
        ("MONDAY_WebGL2_8008", "http://127.0.0.1:8008/api/entity/status"),
        ("StreamsHub100_8010", "http://127.0.0.1:8010/api/streams/status"),
        ("Proxy_8000_to_8010", "http://127.0.0.1:8000/api/streams/status"),
    ]
    for name, url in endpoints:
        try:
            r = requests.get(url, timeout=5)
            st = "PASS" if r.status_code == 200 else "FAIL"
            record(name, st, f"HTTP {r.status_code} ({len(r.content)} bytes)")
        except Exception as ex:
            record(name, "FAIL", str(ex)[:140])

    # 2. Permanent Render 24/7 Cloud Gateway
    try:
        r = requests.get("https://sovereigncore-gateway.onrender.com/api/streams/status", timeout=20)
        j = r.json()
        st = "PASS" if (j.get("stripe_key_mode") == "LIVE" and j.get("streams_count") == 100) else "WARN"
        record("Render_Cloud_Gateway", st, f"v{j.get('version')} | streams={j.get('streams_count')} | Stripe={j.get('stripe_key_mode')}")
    except Exception as ex:
        record("Render_Cloud_Gateway", "WARN", f"Unreachable/waking: {str(ex)[:120]}")

    # 3. Chaos Failover: Stop port 8010 and prove Autonomous Engine auto-heals it
    subprocess.run(
        [
            "powershell.exe", "-NoProfile", "-Command",
            "Get-NetTCPConnection -LocalPort 8010 -State Listen -ErrorAction SilentlyContinue | "
            "Select-Object -ExpandProperty OwningProcess -Unique | "
            "ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }"
        ],
        capture_output=True, text=True, timeout=10,
    )
    time.sleep(0.4)
    subprocess.run([sys.executable, os.path.join(ROOT, "modules", "sovereign_autonomous_revenue_engine.py"), "--once"], cwd=ROOT, capture_output=True, text=True, timeout=40)
    recovered = False
    for _ in range(16):
        try:
            chk = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=2).json()
            if chk.get("streams_count") == 100:
                recovered = True
                break
        except Exception:
            time.sleep(0.5)
    record("SelfHealing_Failover_8010", "PASS" if recovered else "FAIL", "Killed 8010 -> auto-restarted -> 100 streams HTTP 200" if recovered else "Failed to recover")

    # 4. LIVE Stripe Checkout (Stream #100 Apex) + Forged Webhook Rejection
    try:
        r1 = requests.post("http://127.0.0.1:8010/api/streams/checkout", json={"sku": "oracle_apex_100_all_access", "email": "Toomer1980@gmail.com"}, timeout=20)
        j1 = r1.json()
        ok1 = bool(r1.status_code == 200 and j1.get("ok") and j1.get("mode") == "LIVE" and str(j1.get("session_id", "")).startswith("cs_live_"))
        record("Stripe_LIVE_Checkout_Stream100", "PASS" if ok1 else "FAIL", f"HTTP {r1.status_code} | mode={j1.get('mode')} | sid={str(j1.get('session_id',''))[:22]}")
    except Exception as ex:
        record("Stripe_LIVE_Checkout_Stream100", "FAIL", str(ex)[:140])

    try:
        r2 = requests.post("http://127.0.0.1:8010/api/streams/webhook", json={"type": "checkout.session.completed", "data": {"object": {"id": "cs_fake_123"}}}, timeout=10)
        ok2 = r2.status_code in (400, 401, 403)
        record("Stripe_Webhook_SecurityGuard", "PASS" if ok2 else "FAIL", f"Unsigned POST rejected with HTTP {r2.status_code}")
    except Exception as ex:
        record("Stripe_Webhook_SecurityGuard", "FAIL", str(ex)[:140])

    # 5. SQLite Integrity Across All 4 Production Databases
    for rel in ("data/monday_entity_memory.db", "data/pronode_crm.db", "data/stream_orders.db", "data/stream_learning_engine.db"):
        fp = os.path.join(ROOT, rel)
        key = "SQLite_" + rel.replace("/", "_").replace(".", "_")
        if not os.path.exists(fp):
            record(key, "WARN", "MISSING")
            continue
        try:
            with sqlite3.connect(fp) as con:
                chk = con.execute("PRAGMA integrity_check").fetchone()[0]
            record(key, "PASS" if chk == "ok" else "FAIL", f"{chk} ({os.path.getsize(fp)} bytes)")
        except Exception as ex:
            record(key, "FAIL", str(ex)[:120])

    # 6. Active Scheduled Task Script Paths + Hardware Headroom
    ps_audit = (
        "$tasks = Get-ScheduledTask | Where-Object { $_.State -in @('Ready','Running') -and $_.TaskName -match '^(OracleSystems|SovereignCore|Monday)' };"
        "$miss = @(); foreach($t in $tasks){ $arg = ($t.Actions | Select-Object -First 1).Arguments; if($arg -match '([A-Za-z]:\\\\[^\"\\s]+\\.(?:py|ps1|bat|cmd))'){ if(-not (Test-Path $Matches[1])){ $miss += ($t.TaskName + ' -> ' + $Matches[1]) } } };"
        "$os = Get-CimInstance Win32_OperatingSystem;"
        "$freeMB = [math]::Round($os.FreePhysicalMemory/1024,0); $totMB = [math]::Round($os.TotalVisibleMemorySize/1024,0);"
        "$pyCnt = (Get-Process -Name python,pythonw -ErrorAction SilentlyContinue).Count;"
        "@{ active=$tasks.Count; missing=$miss; freeMB=$freeMB; totMB=$totMB; pyCount=$pyCnt } | ConvertTo-Json -Compress"
    )
    pr = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps_audit], capture_output=True, text=True, timeout=15)
    if pr.stdout.strip():
        hw = json.loads(pr.stdout.strip())
        miss = hw.get("missing") or []
        if isinstance(miss, str):
            miss = [miss]
        record("ScheduledTasks_Paths", "PASS" if not miss else "WARN", f"All {hw['active']} active task paths exist" if not miss else " | ".join(miss))
        used_pct = round(((hw["totMB"] - hw["freeMB"]) / max(1, hw["totMB"])) * 100.0, 1)
        record("Hardware_RAM", "PASS" if used_pct < 90 else "WARN", f"Used {used_pct}% ({hw['freeMB']} MB free / {hw['totMB']} MB total)")
        record("Python_Process_Count", "PASS" if hw["pyCount"] <= 12 else "WARN", f"{hw['pyCount']} active python/pythonw process(es)")

    disk_free_gb = round(shutil.disk_usage(ROOT).free / (1024 ** 3), 1)
    record("Hardware_Disk_C", "PASS" if disk_free_gb > 10 else "WARN", f"{disk_free_gb} GB free on C:")

    verdict = "READY_FOR_JAN22_AUTONOMOUS_WINDOW" if FAILS == 0 else "ACTION_REQUIRED"
    summary = {"ts_utc": datetime.now(timezone.utc).isoformat(), "fails": FAILS, "warns": WARNS, "verdict": verdict, "checks": RESULTS}
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2)

    print("\n============================================================")
    print(f" VERDICT: {verdict} (Fails: {FAILS} | Warnings: {WARNS})")
    print(f" Report : {REPORT_PATH}")
    print("============================================================")


if __name__ == "__main__":
    main()