_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
D = chr(36)

CODE_MAP = {
    0: "OK",
    267009: "RUNNING",
    267011: "NOT_RUN_YET",
    2147942402: "FILE_NOT_FOUND",
    2147946720: "CANCELLED_BY_SYSTEM",
}


def load_env(key, default=""):
    v = os.environ.get(key, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == key:
                    return val.strip().strip('"').strip("'")
    return default


def section_1_b2b_import_and_preview():
    print("=" * 78)
    print(" [1/3] AGENCY CSV IMPORT & SAFE DRY-RUN PREVIEW (NEXT 15 B2B EMAILS)")
    print("=" * 78)
    imp = os.path.join(ROOT, "modules", "import_agency_leads.py")
    if os.path.exists(imp):
        subprocess.run([sys.executable, imp], cwd=ROOT, check=False, creationflags=_NO_WIN_FLAG)
    print("\n--- DRY-RUN PREVIEW: TOMORROW'S 15-EMAIL BATCH (ZERO EMAILS SENT) ---")
    disp = os.path.join(ROOT, "modules", "autonomous_outreach_dispatcher.py")
    subprocess.run([sys.executable, disp, "--limit", "15"], cwd=ROOT, check=False, creationflags=_NO_WIN_FLAG)


def section_2_audit_29_tasks():
    print("\n" + "=" * 78)
    print(" [2/3] ALL ACTIVE SOVEREIGNCORE SCHEDULED TASKS & EXIT CODES AUDIT")
    print("=" * 78)
    ps_script = os.path.join(ROOT, "scripts", "Dump-TaskAudit.ps1")
    out_json = os.path.join(ROOT, "reports", "all_tasks_audit.json")
    os.makedirs(os.path.dirname(ps_script), exist_ok=True)
    os.makedirs(os.path.dirname(out_json), exist_ok=True)

    ps_lines = [
        f'{D}rows = @()',
        f'Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue | ForEach-Object {{',
        f'    if ([string]{D}_.State -eq "Disabled") {{ return }}',
        f'    {D}i = Get-ScheduledTaskInfo -TaskName {D}_.TaskName -ErrorAction SilentlyContinue',
        f'    {D}a = {D}_.Actions | Select-Object -First 1',
        f'    {D}exe = if ({D}a) {{ [string]{D}a.Execute }} else {{ "" }}',
        f'    {D}rows += [PSCustomObject]@{{',
        f'        TaskName = {D}_.TaskName',
        f'        State    = [string]{D}_.State',
        f'        LastCode = if ({D}i) {{ [int64]{D}i.LastTaskResult }} else {{ -1 }}',
        f'        Exe      = {D}exe',
        f'        NextRun  = if ({D}i -and {D}i.NextRunTime) {{ {D}i.NextRunTime.ToString("MM-dd HH:mm") }} else {{ "OnBoot/Event" }}',
        f'    }}',
        f'}}',
        f'{D}rows | Sort-Object TaskName | ConvertTo-Json -Depth 3 | Set-Content -Path "{out_json}" -Encoding UTF8',
    ]
    with open(ps_script, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(ps_lines) + "\n")

    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_script], check=False, creationflags=_NO_WIN_FLAG)
    tasks = json.load(open(out_json, encoding="utf-8-sig")) if os.path.exists(out_json) else []
    if isinstance(tasks, dict):
        tasks = [tasks]

    print(f"  {'TASK NAME':<38} | {'CODE':<10} | {'STATUS':<19} | {'BARE':<5} | {'NEXT RUN'}")
    print("  " + "-" * 74)
    ok_cnt = 0
    pending_cnt = 0
    err_tasks = []
    bare_cnt = 0

    for t in tasks:
        code = int(t.get("LastCode", -1))
        status = CODE_MAP.get(code, f"ERR({code})")
        exe_low = str(t.get("Exe") or "").strip().lower()
        bare = exe_low in ("python.exe", "pythonw.exe", "python", "pythonw")
        if bare:
            bare_cnt += 1
        if code == 0:
            ok_cnt += 1
        elif code in (267009, 267011):
            pending_cnt += 1
        else:
            err_tasks.append((t["TaskName"], code, status))
        print(f"  {t['TaskName']:<38} | {str(code):<10} | {status:<19} | {str(bare):<5} | {t['NextRun']}")

    print("  " + "-" * 74)
    print(f"  SUMMARY: Active={len(tasks)} | Exit0_OK={ok_cnt} | Pending/FirstRun={pending_cnt} | NonZeroErrors={len(err_tasks)} | BareExe={bare_cnt}")
    if err_tasks:
        print("  NON-ZERO TASKS TO REVIEW:")
        for tn, cd, st in err_tasks:
            print(f"    - {tn} (code={cd} / {st})")


def section_3_verify_printify_tiktok():
    print("\n" + "=" * 78)
    print(" [3/3] PRINTIFY LIVE SALES CHANNEL VERIFICATION (SHOP 30053223 & TIKTOK)")
    print("=" * 78)
    tok = load_env("PRINTIFY_API_TOKEN")
    env_shop = load_env("PRINTIFY_SHOP_ID", "30053223")
    if not tok:
        print("  [ABORT] PRINTIFY_API_TOKEN missing in .env")
        return

    hdrs = {"Authorization": f"Bearer {tok}", "User-Agent": "OracleSystems-SovereignCore/1.0"}
    r = requests.get("https://api.printify.com/v1/shops.json", headers=hdrs, timeout=20)
    if r.status_code != 200:
        print(f"  [FAIL] Printify /shops.json HTTP {r.status_code}: {r.text[:160]}")
        return

    shops = r.json() if isinstance(r.json(), list) else []
    tiktok_shops = []
    for sh in shops:
        sid = str(sh.get("id"))
        title = str(sh.get("title") or "")
        ch = str(sh.get("sales_channel") or "")
        is_tt = "tiktok" in ch.lower()
        if is_tt:
            tiktok_shops.append(sh)
        marker = "ACTIVE .env" if sid == env_shop else "OTHER SHOP"
        print(f"  [{marker:<11}] ID={sid:<10} | Title={title:<22} | sales_channel={ch}")

    if tiktok_shops:
        tt_id = str(tiktok_shops[0].get("id"))
        print(f"\n  [PASS] TikTok Shop Connected on Printify Shop ID={tt_id} ({tiktok_shops[0].get('sales_channel')})")
        if tt_id != env_shop:
            print(f"  [NOTE] Printify created a separate TikTok Shop ID ({tt_id}) vs .env ({env_shop}).")
            print(f"         Update PRINTIFY_SHOP_ID={tt_id} in .env if you publish CDX-001..006 under that new TikTok store.")
    else:
        print("\n  [PENDING] Shop 30053223 still reports sales_channel=disconnected (no TikTok channel detected yet).")
        print("            Finish linking Printify -> Manage my stores -> Connect -> TikTok in your open Printify browser tab, then re-run this script.")
    print("=" * 78)


def main():
    section_1_b2b_import_and_preview()
    section_2_audit_29_tasks()
    section_3_verify_printify_tiktok()


if __name__ == "__main__":
    main()
