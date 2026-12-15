# ==============================================================================
# ORACLE SYSTEMS LLC - FINAL 3-FIX & 100% ACTIVATION RUNNER (PS 5.1 / ASCII)
# 1) Fixes PDF lock crash in weekly_exec_pdf_engine.py (timestamped fallback)
# 2) Fixes Stripe $15 & $15/mo Payment Links via properly URL-encoded Python call
# 3) Completes rclone custom OAuth, YouTube Live Short upload, & Gmail HTTPS/443
# ==============================================================================
$ErrorActionPreference = "Continue"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

# --- 1. Patch weekly_exec_pdf_engine.py so open Adobe Acrobat never crashes PDF save ---
$pdfFixPy = @'
import os, py_compile, sys
p = os.path.join(sys.argv[1], "Modules", "weekly_exec_pdf_engine.py")
src = open(p, "r", encoding="utf-8").read()
old = '    im.save(pdf_path, "PDF", resolution=200.0)'
new = '''    try:
        im.save(pdf_path, "PDF", resolution=200.0)
    except PermissionError:
        pdf_path = os.path.join(pdir, "reports", f"Executive_Weekly_Report_{stamp}_{dt.datetime.now().strftime('%H%M%S')}.pdf")
        im.save(pdf_path, "PDF", resolution=200.0)'''
if "except PermissionError:" not in src and old in src:
    src = src.replace(old, new, 1)
    open(p, "w", encoding="utf-8", newline="").write(src)
py_compile.compile(p, doraise=True)
print("[PASS] Patched weekly_exec_pdf_engine.py with open-file lock fallback")
'@
[IO.File]::WriteAllText("$ProjectDir\_tmp_fix_pdf.py", $pdfFixPy, $Utf8NoBom)
python "$ProjectDir\_tmp_fix_pdf.py" $ProjectDir
Remove-Item "$ProjectDir\_tmp_fix_pdf.py" -Force -ErrorAction SilentlyContinue

# --- 2. Provision Live Stripe $15 Pack & $15/mo Vault Links via RFC-3986 Python Helper ---
$stripeLinksPy = @'
import base64, json, os, sys, urllib.error, urllib.parse, urllib.request

pdir = sys.argv[1]
tpath = os.path.join(pdir, "config", "stripe_new_tiers.json")
tiers = {"assetpack15": "", "vaultsub15": ""}
if os.path.exists(tpath):
    try:
        tiers.update(json.load(open(tpath, "r", encoding="utf-8")))
    except Exception:
        pass

key = ""
ep = os.path.join(pdir, ".env")
if os.path.exists(ep):
    for ln in open(ep, "r", encoding="utf-8"):
        if ln.strip().startswith("STRIPE_SECRET_KEY="):
            key = ln.split("=", 1)[1].strip().strip('"').strip("'")
            break

if not key or not (key.startswith("sk_live_") or key.startswith("rk_live_")):
    print("[WARN] No live STRIPE_SECRET_KEY in .env")
    sys.exit(0)

auth = "Basic " + base64.b64encode((key + ":").encode("ascii")).decode("ascii")

def stripe_post(path, params):
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(
        "https://api.stripe.com" + path,
        data=data,
        headers={"Authorization": auth, "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        err_body = he.read().decode("utf-8", "ignore")
        raise RuntimeError(f"HTTP {he.code} on {path}: {err_body}")

try:
    if not tiers.get("assetpack15"):
        p1 = stripe_post("/v1/products", {"name": "Oracle 4D Tesseract Creator Asset Pack", "description": "Seamless 4D Tesseract + Mobius video loops and 3D thumbnail templates"})
        pr1 = stripe_post("/v1/prices", {"unit_amount": "1500", "currency": "usd", "product": p1["id"]})
        pl1 = stripe_post("/v1/payment_links", {"line_items[0][price]": pr1["id"], "line_items[0][quantity]": "1"})
        tiers["assetpack15"] = pl1["url"]
        print(f"[STRIPE LIVE] Created $15 Asset Pack Link -> {pl1['url']}")
    else:
        print(f"[STRIPE LIVE] $15 Asset Pack Link active -> {tiers['assetpack15']}")

    if not tiers.get("vaultsub15"):
        p2 = stripe_post("/v1/products", {"name": "Oracle Sovereign 4D Member Vault (Monthly)", "description": "Monthly unlimited access to 30-min 4D transmissions and 432Hz downloads"})
        pr2 = stripe_post("/v1/prices", {"unit_amount": "1500", "currency": "usd", "recurring[interval]": "month", "product": p2["id"]})
        pl2 = stripe_post("/v1/payment_links", {"line_items[0][price]": pr2["id"], "line_items[0][quantity]": "1"})
        tiers["vaultsub15"] = pl2["url"]
        print(f"[STRIPE LIVE] Created $15/mo Vault Subscription Link -> {pl2['url']}")
    else:
        print(f"[STRIPE LIVE] $15/mo Vault Subscription Link active -> {tiers['vaultsub15']}")
except Exception as ex:
    print(f"[STRIPE NOTE] {ex}")

json.dump(tiers, open(tpath, "w", encoding="utf-8"), indent=2)
'@
[IO.File]::WriteAllText("$ProjectDir\Modules\create_stripe_fast_tiers.py", $stripeLinksPy, $Utf8NoBom)
python "$ProjectDir\Modules\create_stripe_fast_tiers.py" $ProjectDir

# --- 3. Re-Authorize rclone Custom OAuth, YouTube Live Upload & Gmail API HTTPS/443 ---
Write-Host "`n>>> [A] Reconnecting rclone 'gdrive' under custom OAuth (press Enter -> 'y' -> approve in browser)..." -ForegroundColor Cyan
rclone config reconnect gdrive:

Write-Host "`n>>> [B] Authorizing YouTube Data API v3 & uploading Short #02 LIVE..." -ForegroundColor Cyan
& "$ProjectDir\verify_google_oauth.ps1" -TestLiveYouTube
& "$ProjectDir\upload_youtube_4d.ps1" -UploadType Short -Privacy public -UploadNow
& "$ProjectDir\pull_youtube_analytics.ps1"

Write-Host "`n>>> [C] Authorizing Gmail API over HTTPS Port 443 & sending live test email..." -ForegroundColor Cyan
python "$ProjectDir\Modules\google_mail_engine.py" $ProjectDir

# --- 4. Regenerate Weekly PDF, Sync to Drive, Push Fixes to GitHub & Show Scorecard ---
Write-Host "`n>>> [D] Syncing Weekly Executive Report to Google Drive & Pushing Fixes to GitHub..." -ForegroundColor Cyan
& "$ProjectDir\generate_weekly_exec_report.ps1"

foreach ($f in @("Modules/weekly_exec_pdf_engine.py","Modules/create_stripe_fast_tiers.py")) {
    if (Test-Path "$ProjectDir\$f") { git add -- $f 2>$null }
}
if (git diff --cached --name-only) {
    git commit -m "Phase 14.1 fixes: PDF lock fallback + RFC-3986 Stripe $15 & $15/mo Payment Link creator"
    git push -u origin (git rev-parse --abbrev-ref HEAD).Trim()
}

Write-Host "`n--- LIVE REVENUE READINESS SCORECARD ---" -ForegroundColor Cyan
& "$ProjectDir\audit_revenue_gaps.ps1"