import glob
import json
import os
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable

OLD_ID = "AgTOPUkW_qM"
NEW_ID = "oyG6y1fFBy0"
STUCK_DUP_ID = "nTxoFyKZNi0"
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
D = chr(36)

print("=" * 74)
print(" RESTARTING PORT 8010 + UPDATING B2B EP06 LINKS + PRIVATIZING DUPLICATE")
print("=" * 74)

# A. Restart local revenue_streams_hub.py cleanly on Port 8010
kill_ps = (
    f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
    f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py' }} | "
    f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue; Write-Host ('  [STOPPED] Old Port 8010 PID=' + {D}_.ProcessId) }}"
)
subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
time.sleep(1)

flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=flags)

local_ok = False
for _ in range(15):
    time.sleep(1)
    try:
        r = requests.get("http://127.0.0.1:8010/catalog", timeout=3)
        if r.status_code == 200:
            has_hero = "SOVEREIGN_VISUAL_UPGRADE_V2" in r.text
            print(f"  [LOCAL 8010] HTTP 200 | Upgraded4KVisuals={has_hero} | URL=http://127.0.0.1:8010/catalog")
            local_ok = True
            break
    except Exception:
        pass
if not local_ok:
    print("  [WARN] Local Port 8010 did not respond within 15s.")

# Check Render live catalog for the newly deployed upgrade
try:
    rr = requests.get("https://sovereigncore-gateway.onrender.com/catalog", timeout=30)
    r_hero = "SOVEREIGN_VISUAL_UPGRADE_V2" in rr.text
    print(f"  [RENDER LIVE] HTTP {rr.status_code} | Upgraded4KVisuals={r_hero} | URL=https://sovereigncore-gateway.onrender.com/catalog")
    if not r_hero:
        print("               (Render may still be finishing build a8ce8615; hard-refresh Ctrl+F5 in 60s.)")
except Exception as ex:
    print(f"  [RENDER ERR] {str(ex)[:120]}")

# B. Update all B2B outreach templates & scripts from old AgTOPUkW_qM -> live processed oyG6y1fFBy0
targets = (
    glob.glob(os.path.join(ROOT, "deliverables", "autonomous_pitches", "*.txt"))
    + glob.glob(os.path.join(ROOT, "deliverables", "*.txt"))
    + [
        os.path.join(ROOT, "modules", "draft_motionvillee_reply.py"),
        os.path.join(ROOT, "modules", "autonomous_outreach_dispatcher.py"),
    ]
)
updated_files = 0
for fp in targets:
    if not os.path.isfile(fp):
        continue
    txt = open(fp, encoding="utf-8-sig", errors="replace").read()
    if OLD_ID in txt:
        new_txt = txt.replace(OLD_ID, NEW_ID)
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_txt)
        updated_files += 1
print(f"  [B2B LINKS] Updated {updated_files} template/script file(s) -> https://youtu.be/{NEW_ID}")

# C. Privatize the duplicate stuck processing copy (nTxoFyKZNi0) on YouTube
if os.path.exists(YT_TOK):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        td = json.load(open(YT_TOK, encoding="utf-8-sig"))
        c = Credentials(
            token=td.get("token"),
            refresh_token=td.get("refresh_token"),
            token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
            client_id=td.get("client_id"),
            client_secret=td.get("client_secret"),
            scopes=td.get("scopes"),
        )
        if c.refresh_token:
            c.refresh(Request())
        yt = build("youtube", "v3", credentials=c)
        yt.videos().update(part="status", body={"id": STUCK_DUP_ID, "status": {"privacyStatus": "private"}}).execute()
        print(f"  [YT CLEANUP] Privatized duplicate stuck Episode 06 ({STUCK_DUP_ID}); kept processed HD https://youtu.be/{NEW_ID}")
    except Exception as ex:
        print(f"  [YT CLEANUP WARN] {str(ex)[:140]}")

print("=" * 74)
