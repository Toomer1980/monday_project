import json
import os
import py_compile
import re
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT_FP = os.path.join(ROOT, "config", "master_catalog_public.json")
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
D = chr(36)

print("=" * 74)
print(" FIXING CDX-004..006 $0 BADGES, /catalog 4K HERO & SCALING B2B TO 15/DAY")
print("=" * 74)

# A. Fix missing/0 price fields for CDX-001..006 in config/master_catalog_public.json
CODEX_PRICES = {
    "CDX-001": 28, "CDX-002": 29, "CDX-003": 31,
    "CDX-004": 34, "CDX-005": 39, "CDX-006": 47,
}
if os.path.exists(CAT_FP):
    cat = json.load(open(CAT_FP, encoding="utf-8-sig"))
    streams = cat.get("streams") if isinstance(cat, dict) else (cat if isinstance(cat, list) else [])
    fixed_cnt = 0
    for s in streams:
        sku = str(s.get("sku", "")).upper()
        if sku in CODEX_PRICES:
            p = CODEX_PRICES[sku]
            if not s.get("price_usd") or float(s.get("price_usd") or 0) == 0 or not s.get("price") or float(s.get("price") or 0) == 0:
                s["price_usd"] = p
                s["price"] = p
                s["one_time_usd"] = p
                fixed_cnt += 1
    with open(CAT_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cat, f, indent=2)
    print(f"  [CATALOG PRICES] Fixed {fixed_cnt} Codex SKU price field(s) in config/master_catalog_public.json")

# B. Ensure /catalog HTML itself contains SOVEREIGN_VISUAL_UPGRADE_V2 (fix why earlier inject missed /catalog)
if os.path.exists(HUB_FP):
    orig = open(HUB_FP, encoding="utf-8-sig").read()
    src = orig
    # Inject visual upgrade into ALL </head> tags in revenue_streams_hub.py that do not yet have it
    if "SOVEREIGN_VISUAL_UPGRADE_V2" in src:
        # Check if /catalog route uses a different </head> than the first one
        parts = src.split("</head>")
        if len(parts) > 2:
            m = re.search(r"(<style>\s*/\* SOVEREIGN_VISUAL_UPGRADE_V2 \*/[\s\S]*?</script>\s*)", src)
            if m:
                block = m.group(1)
                new_parts = [parts[0]]
                injected_extra = 0
                for p in parts[1:]:
                    if "SOVEREIGN_VISUAL_UPGRADE_V2" not in new_parts[-1]:
                        new_parts[-1] = new_parts[-1] + block
                        injected_extra += 1
                    new_parts.append(p)
                if injected_extra:
                    src = "</head>".join(new_parts)
                    with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
                        f.write(src)
                    py_compile.compile(HUB_FP, doraise=True)
                    print(f"  [CATALOG UI] Injected 4K Visual Upgrade V2 into {injected_extra} additional HTML template(s) in revenue_streams_hub.py")

    # Also ensure SVG price badge reads price_usd or price or one_time_usd
    src2 = open(HUB_FP, encoding="utf-8-sig").read()
    if 'item.get("price_usd", 0)' in src2:
        src2 = src2.replace('item.get("price_usd", 0)', '(item.get("price_usd") or item.get("one_time_usd") or item.get("price") or item.get("monthly_usd") or 0)')
        with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src2)
        py_compile.compile(HUB_FP, doraise=True)
        print("  [SVG PRICE FIX] Updated SVG card price fallback chain in revenue_streams_hub.py")

# C. Restart Local Port 8010 & Verify Upgraded4KVisuals=True + CDX-004 SVG != $0
kill_ps = (
    f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
    f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py' }} | "
    f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue }}"
)
subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
time.sleep(1)
subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
for _ in range(12):
    time.sleep(1)
    try:
        r = requests.get("http://127.0.0.1:8010/catalog", timeout=3)
        if r.status_code == 200:
            has_v2 = "SOVEREIGN_VISUAL_UPGRADE_V2" in r.text
            svg4 = requests.get("http://127.0.0.1:8010/api/sku-art/CDX-004.svg", timeout=3).text
            has_34 = "$34" in svg4
            print(f"  [LOCAL 8010 VERIFY] HTTP 200 | Upgraded4KVisuals={has_v2} | CDX-004_Shows_$34={has_34}")
            break
    except Exception:
        pass

# D. Scale SovereignCore_DailyOutreachDispatch from --limit 5 to --limit 15 & Audit AutoReplenish
ps_fp = os.path.join(ROOT, "scripts", "Scale-B2B-15PerDay.ps1")
disp_py = os.path.join(ROOT, "modules", "autonomous_outreach_dispatcher.py")
ps_lines = [
    f'{D}act = New-ScheduledTaskAction -Execute "{PYW}" -Argument \'"{disp_py}" --send --limit 15\' -WorkingDirectory "{ROOT}"',
    f'Set-ScheduledTask -TaskName "SovereignCore_DailyOutreachDispatch" -Action {D}act | Out-Null',
    f'Write-Host "  [SCALED B2B] SovereignCore_DailyOutreachDispatch -> --send --limit 15 (450 leads/mo Base Plan)"',
    f'{D}rep = Get-ScheduledTask -TaskName "SovereignCore_B2B_AutoReplenish_Weekly" -ErrorAction SilentlyContinue',
    f'if ({D}rep) {{ {D}a = {D}rep.Actions | Select-Object -First 1; Write-Host ("  [REPLENISH TASK] " + {D}a.Execute + " " + {D}a.Arguments) }}',
]
with open(ps_fp, "w", encoding="ascii", newline="\n") as f:
    f.write("\n".join(ps_lines) + "\n")
res = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_fp], capture_output=True, text=True)
print(res.stdout.strip())
print("=" * 74)
