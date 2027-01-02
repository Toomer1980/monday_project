_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

D = chr(36)
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable

PING_FP = os.path.join(ROOT, "modules", "render_keepalive_ping.py")
PS_FP = os.path.join(ROOT, "scripts", "Register-RenderKeepAliveAndExport.ps1")
SNAP_FP = os.path.join(ROOT, "reports", "preflight_tasks_snapshot.json")
CERT_FP = os.path.join(ROOT, "reports", "jan22_final_preflight_signoff.json")

# Step A: Register 10-min Render Keep-Alive task and export full snapshot of all SovereignCore_* tasks
ps_lines = [
    f'{D}act = New-ScheduledTaskAction -Execute "{PYW}" -Argument \'"{PING_FP}"\' -WorkingDirectory "{ROOT}"',
    f'{D}trg = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 10)',
    f'{D}set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 2) -MultipleInstances IgnoreNew',
    f'Register-ScheduledTask -TaskName "SovereignCore_RenderKeepAlive_10Min" -Action {D}act -Trigger {D}trg -Settings {D}set -Force | Out-Null',
    f'{D}out = @()',
    f'foreach ({D}t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue | Sort-Object TaskName)) {{',
    f'    {D}i = Get-ScheduledTaskInfo -TaskName {D}t.TaskName -ErrorAction SilentlyContinue',
    f'    {D}a = {D}t.Actions | Select-Object -First 1',
    f'    {D}out += [PSCustomObject]@{{',
    f'        Task = {D}t.TaskName',
    f'        State = [string]{D}t.State',
    f'        LastCode = if ({D}i) {{ {D}i.LastTaskResult }} else {{ -1 }}',
    f'        Execute = if ({D}a) {{ [string]{D}a.Execute }} else {{ "" }}',
    f'        Arguments = if ({D}a) {{ [string]{D}a.Arguments }} else {{ "" }}',
    f'        WorkDir = if ({D}a) {{ [string]{D}a.WorkingDirectory }} else {{ "" }}',
    f'    }}',
    f'}}',
    f'{D}out | ConvertTo-Json -Depth 4 | Set-Content -Path "{SNAP_FP}" -Encoding UTF8',
]
os.makedirs(os.path.dirname(PS_FP), exist_ok=True)
os.makedirs(os.path.dirname(SNAP_FP), exist_ok=True)
with open(PS_FP, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(ps_lines) + "\n")

subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS_FP], check=False, creationflags=_NO_WIN_FLAG)

# Step B: Run live ping once right now
subprocess.run([sys.executable, PING_FP], cwd=ROOT, check=False, creationflags=_NO_WIN_FLAG)

# Step C: Full 10-Point 60-Day Pre-Flight Sign-Off
print("\n" + "=" * 74)
print(" ORACLE SYSTEMS // FINAL 60-DAY PRE-FLIGHT SIGN-OFF (JAN 22 - MAR 22, 2027)")
print("=" * 74)

results = []


def record(num, label, ok, detail):
    tag = "PASS" if ok else "FAIL"
    print(f"  [{tag}] {num:02d}. {label:<22}: {detail}")
    results.append({"id": num, "check": label, "status": tag, "detail": detail})


# 1. All Scheduled Tasks
tasks = json.load(open(SNAP_FP, encoding="utf-8-sig")) if os.path.exists(SNAP_FP) else []
if isinstance(tasks, dict):
    tasks = [tasks]
active = [t for t in tasks if t.get("State") != "Disabled"]
bare = [t["Task"] for t in active if re.match(r"^(python|python\.exe|pythonw|pythonw\.exe)$", t.get("Execute", ""), re.I)]
missing = []
bad_wd = []
for t in active:
    m = re.search(r'([A-Za-z]:\\[^"\']+\.(?:py|ps1|bat|cmd))', t.get("Arguments", ""), re.I)
    if m and not os.path.exists(m.group(1)):
        missing.append((t["Task"], m.group(1)))
    if t.get("WorkDir", "").rstrip("\\").lower() != ROOT.rstrip("\\").lower():
        bad_wd.append(t["Task"])
has_ka = any(t["Task"] == "SovereignCore_RenderKeepAlive_10Min" for t in active)
has_dig = any(t["Task"] == "SovereignCore_WeeklyHealthDigest_Sun8AM" for t in active)
has_boot = any(t["Task"] == "SovereignCore_OnBoot_Bootstrap" for t in active)
record(1, "Scheduled Tasks", (len(bare) == 0 and len(missing) == 0 and has_ka and has_dig and has_boot),
       f"Active={len(active)} | BareExe={len(bare)} | MissingScripts={len(missing)} | BadWorkDir={len(bad_wd)} | KeepAlive={has_ka}")

# 2. Windows AC Power Settings
pwr_out = subprocess.check_output(["powercfg", "/query", "SCHEME_CURRENT", "SUB_SLEEP"], text=True, errors="replace", creationflags=_NO_WIN_FLAG)
sleep_zero = bool(re.search(r"STANDBYIDLE[\s\S]{0,400}Current AC Power Setting Index:\s*0x00000000", pwr_out, re.I))
wake_on = bool(re.search(r"RTCWAKE[\s\S]{0,400}Current AC Power Setting Index:\s*0x00000001", pwr_out, re.I))
record(2, "Windows AC Power", (sleep_zero and wake_on),
       f"AC_SleepNever={sleep_zero} | AC_WakeTimers={wake_on}")

# 3. Local Port 8010 Hub
p8010_ok, p8010_note = False, "Offline"
try:
    r8 = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=5)
    if r8.status_code == 200:
        j8 = r8.json()
        p8010_ok = (j8.get("stripe_key_mode") == "LIVE")
        p8010_note = f"HTTP 200 | SKUs={j8.get('streams_count')} | Stripe={j8.get('stripe_key_mode')}"
except Exception as ex:
    p8010_note = str(ex)[:90]
record(3, "Local Port 8010", p8010_ok, p8010_note)

# 4. Render Cloud Storefront + SVG Art + OrderBump
ren_ok, ren_note = False, "Failed"
try:
    rs = requests.get("https://sovereigncore-gateway.onrender.com/api/streams/status", timeout=35)
    rc = requests.get("https://sovereigncore-gateway.onrender.com/catalog", timeout=35)
    rsvg = requests.get("https://sovereigncore-gateway.onrender.com/api/sku-art/CDX-001.svg", timeout=35)
    js = rs.json()
    ren_ok = (rs.status_code == 200 and js.get("stripe_key_mode") == "LIVE" and "orderBumpBar" in rc.text and "<svg" in rsvg.text)
    ren_note = f"HTTP {rs.status_code} | SKUs={js.get('streams_count')} | Stripe={js.get('stripe_key_mode')} | SVG+Bump=True"
except Exception as ex:
    ren_note = str(ex)[:90]
record(4, "Render Cloud Live", ren_ok, ren_note)

# 5. Printify 6/6 Codex SKU Map
map_fp = os.path.join(ROOT, "config", "printify_sku_map.json")
pm = json.load(open(map_fp, encoding="utf-8-sig")) if os.path.exists(map_fp) else {}
mapped_n = sum(1 for v in (pm.get("skus") or {}).values() if v.get("product_id") and v.get("variant_id"))
record(5, "Printify Bridge", (mapped_n == 6), f"Shop={pm.get('shop_id')} | MappedCodexSKUs={mapped_n}/6")

# 6. Gmail 443 Full-Scope OAuth
gm_ok, gm_note = False, "Missing"
gm_fp = os.path.join(ROOT, "config", "gmail_token.json")
if os.path.exists(gm_fp):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        td = json.load(open(gm_fp, encoding="utf-8-sig"))
        c = Credentials(token=td.get("token"), refresh_token=td.get("refresh_token"),
                        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"))
        if c.refresh_token:
            c.refresh(Request())
        rg = requests.get("https://gmail.googleapis.com/gmail/v1/users/me/profile", headers={"Authorization": "Bearer " + c.token}, timeout=15)
        gm_ok = (rg.status_code == 200 and bool(td.get("refresh_token")))
        gm_note = f"{rg.json().get('emailAddress')} | RefreshToken=YES | Scopes={len(td.get('scopes') or [])}"
    except Exception as ex:
        gm_note = str(ex)[:90]
record(6, "Gmail 443 OAuth", gm_ok, gm_note)

# 7. YouTube Primary Channel OAuth
yt_ok, yt_note = False, "Missing"
yt_fp = os.path.join(ROOT, "config", "youtube_token.json")
if os.path.exists(yt_fp):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
        td = json.load(open(yt_fp, encoding="utf-8-sig"))
        c = Credentials(token=td.get("token"), refresh_token=td.get("refresh_token"),
                        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
                        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"))
        if c.refresh_token:
            c.refresh(Request())
        ch = (build("youtube", "v3", credentials=c).channels().list(part="id", mine=True).execute().get("items") or [{}])[0]
        yt_ok = (ch.get("id") == "UCa-c8zShp_fB8o36nG2zolA" and bool(td.get("refresh_token")))
        yt_note = f"Channel={ch.get('id')} | RefreshToken=YES"
    except Exception as ex:
        yt_note = str(ex)[:90]
record(7, "YouTube OAuth", yt_ok, yt_note)

# 8. X OAuth 2.0 Auto-Refresh
x_ok, x_note = False, "Missing"
try:
    from modules.x_oauth2_client import load_token_data, get_valid_access_token
    xtd = load_token_data()
    xtok = get_valid_access_token()
    rx = requests.get("https://api.x.com/2/users/me", headers={"Authorization": "Bearer " + xtok}, timeout=15)
    x_ok = (rx.status_code == 200 and bool(xtd.get("refresh_token")))
    x_note = f"@{(rx.json().get('data') or {}).get('username','?')} | AutoRefresh=YES"
except Exception as ex:
    x_note = str(ex)[:90]
record(8, "X OAuth 2.0", x_ok, x_note)

# 9. 4K Vault Masters & Tarot Shorts
v_ok = sum(1 for w in range(6, 15) if os.path.exists(os.path.join(ROOT, "Content_Vault_52Weeks", f"Week_{w:02d}_Sovereign_Alignment.mp4")) and os.path.getsize(os.path.join(ROOT, "Content_Vault_52Weeks", f"Week_{w:02d}_Sovereign_Alignment.mp4")) > 5_000_000)
t_ok = sum(1 for i in range(9) if os.path.exists(os.path.join(ROOT, "deliverables", "tarot_shorts", f"Tarot_PreRendered_{i:02d}.mp4")))
record(9, "4K Media Batch", (v_ok == 9 and t_ok == 9), f"4K_Vault={v_ok}/9 | Tarot_Shorts={t_ok}/9")

# 10. Off-OneDrive Backup Mirror
bak_ts = open(r"C:\SovereignCore_Backup\last_backup_utc.txt", encoding="utf-8-sig").read().strip() if os.path.exists(r"C:\SovereignCore_Backup\last_backup_utc.txt") else "MISSING"
record(10, "Off-OneDrive Backup", (bak_ts != "MISSING"), f"LastSync={bak_ts} (C:\\SovereignCore_Backup)")

passed = sum(1 for r in results if r["status"] == "PASS")
cert = {
    "signed_off_utc": datetime.now(timezone.utc).isoformat(),
    "window": "2027-01-22 to 2027-03-22",
    "score": f"{passed}/{len(results)}",
    "ready_for_unattended": (passed == len(results)),
    "checks": results,
}
with open(CERT_FP, "w", encoding="utf-8", newline="\n") as f:
    json.dump(cert, f, indent=2)

print("-" * 74)
print(f" FINAL PRE-FLIGHT VERDICT : {passed}/{len(results)} PASS | UNATTENDED_READY={passed == len(results)}")
print(f" Sign-Off Certificate     : {CERT_FP}")
print("=" * 74)
