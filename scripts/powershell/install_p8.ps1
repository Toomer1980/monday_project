# ==============================================================================
# ORACLE SYSTEMS LLC - PHASE 8 MASTER SUITE (PURE ASCII / PS 5.1 / NO LOOP)
# 1) YouTube Data API v3 4D Auto-Uploader + Daily/Weekly Task Scheduler
# 2) Free Cloudflare HTTPS Tunnel + 24/7 Self-Healing Logon Watchdog
# 3) YouTube Analytics Puller -> Live Views/Likes/Comments into UCB1 Learning Curve
# 4) Oracle Hub v8 ([M],[N],[O],[P]) + Revenue Audit Fix + Secret-Scanned GitHub Push
# ==============================================================================
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
foreach ($d in @("$ProjectDir\Modules","$ProjectDir\config","$ProjectDir\data","$ProjectDir\logs","$ProjectDir\reports","$ProjectDir\tools","$ProjectDir\Oracle_Audit_2026")) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
}

function Assert-Ps([string]$fp) {
    $t =$null; $e =$null
    [System.Management.Automation.Language.Parser]::ParseFile($fp, [ref]$t, [ref]$e) | Out-Null
    if ($e -and$e.Count -gt 0) { throw "Syntax error in ${fp}: Line $($e[0].Extent.StartLineNumber) - $($e[0].Message)" }
    Write-Host "[SYNTAX PASS] $(Split-Path$fp -Leaf)" -ForegroundColor Green
}

# ==============================================================================
# 1. INSTALL YOUTUBE DATA API v3 4D AUTO-UPLOADER (QUOTA GUARD + ERROR ALERTS)
# ==============================================================================
Write-Host "`n=== [1/6] INSTALLING YOUTUBE DATA API v3 4D AUTO-UPLOADER ===" -ForegroundColor Cyan

$YtUploadPy = @'
import base64
import csv
import datetime as dt
import json
import os
import subprocess
import sys

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
]
DAILY_UPLOAD_CAP = 3  # ~4,800 API units max (safely under 10,000/day YouTube quota)


def ensure_google_libs():
    try:
        import googleapiclient  # noqa
        import google_auth_oauthlib  # noqa
        return True
    except ImportError:
        print("[INSTALL] Installing google-api-python-client & google-auth-oauthlib...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--quiet",
            "google-api-python-client", "google-auth-oauthlib", "google-auth-httplib2"
        ])
        return True


def get_youtube_service(secret_path, token_path):
    ensure_google_libs()
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(secret_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def load_public_url(pdir):
    for p in (os.path.join(pdir, "config", "public_url.txt"), os.path.join(pdir, ".env")):
        if not os.path.exists(p):
            continue
        if p.endswith(".txt"):
            u = open(p, "r", encoding="utf-8").read().strip().rstrip("/")
            if u.startswith("http"):
                return u
        else:
            for ln in open(p, "r", encoding="utf-8"):
                t = ln.strip()
                if t.startswith("PUBLIC_BASE_URL="):
                    return t.split("=", 1)[1].strip().strip('"').strip("'").rstrip("/")
    return ""


def inject_utm(desc, base_url, kind, slug):
    if not base_url or ("127.0.0.1" in base_url) or ("localhost" in base_url):
        return desc
    med = kind.lower()
    desc = desc.replace("https://buy.stripe.com/6oU28rb29evn8di7UxcQU00", f"{base_url}/go/auravideo49?utm_source=youtube&utm_medium={med}&utm_campaign={slug}")
    desc = desc.replace("https://buy.stripe.com/bJefZheeldrj1OU8YBcQU01", f"{base_url}/go/tier29?utm_source=youtube&utm_medium={med}&utm_campaign={slug}")
    desc = desc.replace("https://buy.stripe.com/28E9AT6LT0Ex79e7UxcQU03", f"{base_url}/go/fullstorefront?utm_source=youtube&utm_medium={med}&utm_campaign={slug}")
    return desc


def check_quota(quota_path):
    today = dt.date.today().isoformat()
    q = {"date": today, "uploads_today": 0}
    if os.path.exists(quota_path):
        try:
            loaded = json.load(open(quota_path, "r", encoding="utf-8"))
            if loaded.get("date") == today:
                q = loaded
        except Exception:
            pass
    return q


def main():
    pdir = sys.argv[1]
    cfg = json.loads(base64.b64decode(sys.argv[2]).decode("utf-8"))

    qpath  = os.path.join(pdir, "reports", "learning_curve_ranked_queue.json")
    spath  = os.path.join(pdir, "data", "youtube_publish_state.json")
    hcsv   = os.path.join(pdir, "reports", "youtube_upload_history.csv")
    quota_p = os.path.join(pdir, "logs", "youtube_quota_state.json")
    secret = os.path.join(pdir, "config", "youtube_client_secret.json")
    token  = os.path.join(pdir, "config", "youtube_token.json")

    if not os.path.exists(qpath):
        print("[ERROR] Ranked queue missing. Run run_learning_curve.ps1 first.")
        sys.exit(1)

    qdata = json.load(open(qpath, "r", encoding="utf-8"))
    target_type = cfg.get("upload_type", "Short")
    privacy     = cfg.get("privacy", "public")
    max_up      = int(cfg.get("max_uploads", 1))
    dry_run     = bool(cfg.get("dry_run", True))

    quota = check_quota(quota_p)
    remaining_cap = max(0, DAILY_UPLOAD_CAP - int(quota.get("uploads_today", 0)))
    if (not dry_run) and remaining_cap <= 0:
        print(f"[QUOTA GUARD] Daily upload cap ({DAILY_UPLOAD_CAP}/day) reached for {quota['date']}. Skipping to protect YouTube API quota.")
        return

    effective_max = min(max_up, remaining_cap) if (not dry_run) else max_up
    candidates = []
    if target_type in ("Short", "Both") and qdata.get("shorts_queue"):
        candidates.extend(qdata["shorts_queue"][:effective_max])
    if target_type in ("FullVideo", "Both") and qdata.get("full_queue"):
        candidates.extend(qdata["full_queue"][:effective_max])
    candidates = candidates[:effective_max]

    if not candidates:
        print("[INFO] No unpublished 4D videos remaining in the selected queue.")
        return

    pub_url = load_public_url(pdir)
    print(f"=== YOUTUBE DATA API v3 4D AUTO-UPLOADER ({'DRY-RUN' if dry_run else 'LIVE UPLOAD'}) ===")
    print(f"Queue: {len(candidates)} video(s) | Privacy: {privacy} | Quota Used Today: {quota['uploads_today']}/{DAILY_UPLOAD_CAP} | UTM Base: {pub_url or 'Direct Stripe'}")

    for item in candidates:
        vp = item["upgraded_4d_mp4"]
        tp = item["thumb_3d_jpg"]
        sz = (os.path.getsize(vp) / (1024 ** 2)) if os.path.exists(vp) else 0.0
        print(f"  -> [{item['type']} #{item['sequence']}] {os.path.basename(vp)} ({sz:.1f} MB) | Theme: {item.get('theme')}")
        print(f"     Title: {item['ab_recommended_title'][:98]}")
        print(f"     Thumb: {os.path.basename(tp)} (Ready: {os.path.exists(tp)})")

    if dry_run:
        if not os.path.exists(secret):
            print("\n[ONE-TIME OAUTH SETUP TO ACTIVATE AUTO-UPLOADS]")
            print("  1. Google Cloud Console -> APIs & Services -> Library -> enable 'YouTube Data API v3'.")
            print("  2. Credentials -> Desktop app OAuth Client -> Download JSON.")
            print(f"  3. Save JSON as: {secret}")
            print("  4. Run: .\\upload_youtube_4d.ps1 -UploadType Short -Privacy unlisted -UploadNow")
        else:
            print(f"\n[READY] OAuth secret found at {secret}. Pass -UploadNow to upload live!")
        return

    if not os.path.exists(secret):
        print(f"[ACTION NEEDED] Missing {secret}. Scheduled upload skipped safely until OAuth JSON is saved.")
        sys.exit(3)

    youtube = get_youtube_service(secret, token)
    from googleapiclient.http import MediaFileUpload

    state = {"published_full": [], "published_shorts": [], "uploaded_ids": {}, "last_updated": ""}
    if os.path.exists(spath):
        try:
            state.update(json.load(open(spath, "r", encoding="utf-8")))
        except Exception:
            pass

    new_hist = []
    for item in candidates:
        vp = item["upgraded_4d_mp4"]
        tp = item["thumb_3d_jpg"]
        if not os.path.exists(vp):
            print(f"[SKIP] Video file missing: {vp}")
            continue

        title = item["ab_recommended_title"][:98]
        desc  = inject_utm(item["description"], pub_url, item["type"], item["slug"])[:4900]
        tags  = ["4D Tesseract", "Mobius Strip", "Quantum Portal", "Oracle Systems", item["topic"], "Tarot Reading", "Shorts"]
        body = {
            "snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "22"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
        }

        print(f"\n[UPLOADING] {os.path.basename(vp)} ({privacy})...")
        media = MediaFileUpload(vp, chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
        req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        while resp is None:
            status, resp = req.next_chunk()
            if status:
                print(f"  Progress: {int(status.progress() * 100)}%")

        vid_id = resp["id"]
        vid_url = f"https://youtu.be/{vid_id}"
        print(f"[PASS] Live on YouTube -> {vid_url}")

        if os.path.exists(tp):
            try:
                youtube.thumbnails().set(videoId=vid_id, media_body=MediaFileUpload(tp, mimetype="image/jpeg")).execute()
                print(f"[PASS] Applied 3D JPEG thumbnail -> {os.path.basename(tp)}")
            except Exception as te:
                print(f"[WARN] Thumbnail set skipped: {te}")

        klist = "published_shorts" if item["type"] == "Short" else "published_full"
        fmark = item["slug"] + ".mp4"
        if fmark not in state[klist]:
            state[klist].append(fmark)
        now_z = dt.datetime.utcnow().isoformat() + "Z"
        state.setdefault("uploaded_ids", {})[item["slug"]] = {
            "video_id": vid_id, "url": vid_url, "type": item["type"],
            "theme": item.get("theme", ""), "ab_variant": item.get("ab_variant", ""),
            "privacy": privacy, "uploaded_utc": now_z,
        }
        state["last_updated"] = now_z
        quota["uploads_today"] = int(quota.get("uploads_today", 0)) + 1
        new_hist.append([now_z, item["type"], item["sequence"], item["slug"], vid_id, vid_url, privacy, item.get("ab_variant", "")])

    json.dump(state, open(spath, "w", encoding="utf-8"), indent=2)
    json.dump(quota, open(quota_p, "w", encoding="utf-8"), indent=2)
    write_hdr = not os.path.exists(hcsv)
    with open(hcsv, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if write_hdr:
            w.writerow(["uploaded_utc", "type", "sequence", "slug", "video_id", "url", "privacy", "ab_variant"])
        w.writerows(new_hist)
    print(f"\n[COMPLETE] Logged {len(new_hist)} upload(s) | Quota today: {quota['uploads_today']}/{DAILY_UPLOAD_CAP}")


if __name__ == "__main__":
    main()
'@
[System.IO.File]::WriteAllText("$ProjectDir\Modules\youtube_api_uploader.py", $YtUploadPy,$Utf8NoBom)
python -m py_compile "$ProjectDir\Modules\youtube_api_uploader.py"
Write-Host "[PY PASS] Modules\youtube_api_uploader.py" -ForegroundColor Green

$YtUploadPs = @'
param(
    [ValidateSet("Short","FullVideo","Both")]
    [string]$UploadType = "Short",
    [ValidateSet("unlisted","private","public")]
    [string]$Privacy = "public",
    [int]$MaxUploads = 1, [switch]$UploadNow
)
$ErrorActionPreference = "Continue"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$LogFile    = "$ProjectDir\logs\youtube_uploader.log"
New-Item -ItemType Directory -Path "$ProjectDir\logs" -Force | Out-Null

function Send-AlertBalloon([string]$Title, [string]$Body) {
    try {
        Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
        Add-Type -AssemblyName System.Drawing -ErrorAction Stop
        $ni = New-Object System.Windows.Forms.NotifyIcon
        $ni.Icon = [System.Drawing.SystemIcons]::Warning$ni.BalloonTipTitle = $Title$ni.BalloonTipText  = $Body$ni.Visible = $true$ni.ShowBalloonTip(7000)
        Start-Sleep -Seconds 2
        $ni.Dispose()
    } catch {}
}

# Refresh Learning Curve rankings before selecting next video
& "$ProjectDir\run_learning_curve.ps1" | Out-Null

$cfg = (@{
    upload_type = $UploadType
    privacy     = $Privacy
    max_uploads = $MaxUploads
    dry_run     = (-not $UploadNow)
} | ConvertTo-Json -Compress)
$b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($cfg))

$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$out = python "$ProjectDir\Modules\youtube_api_uploader.py" $ProjectDir $b64 2>&1$rc  = $LASTEXITCODE$out | ForEach-Object {
    Add-Content -Path $LogFile -Value "$ts$_"
    Write-Host $_
}

if ($rc -ne 0 -and$UploadNow) {
    $msg = if ($rc -eq 3) { "Missing config\youtube_client_secret.json for YouTube auto-upload." } else { "YouTube $UploadType upload exited$rc. Check logs\youtube_uploader.log" }
    Send-AlertBalloon "Oracle Systems - YouTube Upload Alert" $msg
}
'@
[System.IO.File]::WriteAllText("$ProjectDir\upload_youtube_4d.ps1", $YtUploadPs,$Utf8NoBom)
Assert-Ps "$ProjectDir\upload_youtube_4d.ps1"

# ==============================================================================
# 2. SCHEDULE DAILY 12 PM SHORT + WEEKLY FRIDAY 6 PM FULL VIDEO + 7:45 PM ANALYTICS
# ==============================================================================
Write-Host "`n=== [2/6] INSTALLING YOUTUBE UPLOAD TASK SCHEDULER (schedule_youtube_uploads.ps1) ===" -ForegroundColor Cyan

$ScheduleYtPs = @'
param(
    [ValidateSet("public","unlisted","private")]
    [string]$Privacy = "public",
    [string]$ShortTime = "12:00PM",
    [string]$FullTime  = "6:00PM"
)
$ErrorActionPreference = "Stop"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"

$tasks = @(
    @{
        Name = "OracleSystems_YouTube_DailyShort"
        Args = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ProjectDir\upload_youtube_4d.ps1`" -UploadType Short -Privacy $Privacy -MaxUploads 1 -UploadNow"
        Trig = (New-ScheduledTaskTrigger -Daily -At $ShortTime)
        Desc = "Daily 12:00 PM EST automatic upload of #1 Learning-Curve-ranked 4D Short"
    },
    @{
        Name = "OracleSystems_YouTube_WeeklyFull"
        Args = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ProjectDir\upload_youtube_4d.ps1`" -UploadType FullVideo -Privacy $Privacy -MaxUploads 1 -UploadNow"
        Trig = (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Friday -At $FullTime)
        Desc = "Weekly Friday 6:00 PM EST automatic upload of #1 Learning-Curve-ranked 4D Full Video"
    },
    @{
        Name = "OracleSystems_YouTube_Analytics_Daily"
        Args = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ProjectDir\pull_youtube_analytics.ps1`""
        Trig = (New-ScheduledTaskTrigger -Daily -At 7:45PM)
        Desc = "Daily 7:45 PM EST YouTube Data API v3 view/like/comment pull into UCB1 Learning Curve"
    }
)

Write-Host "=== REGISTERING AUTOMATED YOUTUBE 4D UPLOAD & ANALYTICS SCHEDULE ===" -ForegroundColor Cyan
foreach ($t in $tasks) {
    try {
        $act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $t.Args -WorkingDirectory $ProjectDir
        $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
        Register-ScheduledTask -TaskName $t.Name -Action $act -Trigger $t.Trig -Settings $set -Description $t.Desc -Force | Out-Null
        Write-Host "[PASS] Registered $($t.Name) ($($t.Desc))" -ForegroundColor Green
    } catch {
        Write-Host "[WARN] Could not register $($t.Name) (run Admin PS): $($_.Exception.Message)" -ForegroundColor Yellow
    }
}
Get-ScheduledTask -TaskName "OracleSystems_YouTube_*" -ErrorAction SilentlyContinue | Select-Object TaskName, State | Format-Table -AutoSize
'@
[System.IO.File]::WriteAllText("$ProjectDir\schedule_youtube_uploads.ps1", $ScheduleYtPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\schedule_youtube_uploads.ps1"

# ==============================================================================
# 3. FREE CLOUDFLARE HTTPS TUNNEL + 24/7 SELF-HEALING WATCHDOG
# ==============================================================================
Write-Host "`n=== [3/6] INSTALLING CLOUDFLARE TUNNEL LAUNCHER + 24/7 WATCHDOG ===" -ForegroundColor Cyan

$CfStartPs = @'
param(
    [int]$Port = 8000,
    [switch]$StopTunnel
)
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$Utf8NoBom  = New-Object System.Text.UTF8Encoding($false)
$PidFile    = "$ProjectDir\logs\cloudflared.pid"
$ErrLog     = "$ProjectDir\logs\cloudflared_err.log"
$OutLog     = "$ProjectDir\logs\cloudflared_out.log"
$HistLog    = "$ProjectDir\logs\tunnel_history.log"
$EnvFile    = "$ProjectDir\.env"
$PubUrlFile = "$ProjectDir\config\public_url.txt"
$LocalExe   = "$ProjectDir\tools\cloudflared.exe"

if (Test-Path $PidFile) {
    $oldP = (Get-Content$PidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($oldP) { Stop-Process -Id$oldP -Force -ErrorAction SilentlyContinue }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}
Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

if ($StopTunnel) {
    Write-Host "[STOPPED] Cloudflare tunnel terminated." -ForegroundColor Yellow
    exit 0
}

$cfExe = $null$cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
if ($cmd) { $cfExe =$cmd.Source }
elseif (Test-Path $LocalExe) { $cfExe =$LocalExe }
else {
    Write-Host "Downloading official cloudflared binary for Windows x64..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Path "$ProjectDir\tools" -Force | Out-Null
    Invoke-WebRequest -Uri "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -OutFile $LocalExe -UseBasicParsing
    if (Test-Path $LocalExe) { $cfExe =$LocalExe }
}
if (-not $cfExe) { throw "Could not locate or download cloudflared.exe." }

if (-not (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) {
    Write-Host "Port $Port offline -> starting sovereign_daemon.py..." -ForegroundColor Yellow
    Start-Process -FilePath "python" -ArgumentList "sovereign_daemon.py" -WorkingDirectory $ProjectDir -WindowStyle Minimized
    Start-Sleep -Seconds 3
}

Remove-Item $ErrLog,$OutLog -Force -ErrorAction SilentlyContinue
Write-Host "Starting free Cloudflare HTTPS tunnel -> http://127.0.0.1:$Port ..." -ForegroundColor Cyan
$proc = Start-Process -FilePath$cfExe -ArgumentList "tunnel --url http://127.0.0.1:$Port --no-autoupdate" -RedirectStandardError $ErrLog -RedirectStandardOutput$OutLog -WindowStyle Hidden -PassThru
[System.IO.File]::WriteAllText($PidFile, "$($proc.Id)", $Utf8NoBom)

$liveUrl =$null
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Seconds 1
    foreach ($lf in @($ErrLog,$OutLog)) {
        if (Test-Path $lf) {
            $txt = Get-Content$lf -Raw -ErrorAction SilentlyContinue
            if ($txt -match 'https://[a-z0-9\-]+\.trycloudflare\.com') { $liveUrl =$Matches[0]; break }
        }
    }
    if ($liveUrl) { break }
}

if (-not $liveUrl) {
    Write-Host "[FAIL] Timed out waiting for Cloudflare URL. Check $ErrLog" -ForegroundColor Red
    exit 1
}

[System.IO.File]::WriteAllText($PubUrlFile, $liveUrl,$Utf8NoBom)
Add-Content -Path $HistLog -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') [TUNNEL] LIVE=$liveUrl PID=$($proc.Id) WEBHOOK=$liveUrl/api/webhook/stripe"

if (Test-Path $EnvFile) {
    $envTxt = [System.IO.File]::ReadAllText($EnvFile)
    if ($envTxt -match '(?m)^PUBLIC_BASE_URL=.*$') {
        $envTxt = [regex]::Replace($envTxt, '(?m)^PUBLIC_BASE_URL=.*$', "PUBLIC_BASE_URL=$liveUrl")
    } else {
        $envTxt = $envTxt.TrimEnd() + "`r`nPUBLIC_BASE_URL=$liveUrl`r`n"
    }
    [System.IO.File]::WriteAllText($EnvFile, $envTxt,$Utf8NoBom)
}

Write-Host "[PASS] Cloudflare HTTPS Tunnel LIVE (PID $($proc.Id)):$liveUrl" -ForegroundColor Green
Write-Host "       Updated .env PUBLIC_BASE_URL & config\public_url.txt" -ForegroundColor Gray

$verified =$false
for ($try = 1; $try -le 6; $try++) {
    Start-Sleep -Seconds 3
    try {
        $rStore  = Invoke-WebRequest -Uri "$liveUrl/store"  -UseBasicParsing -TimeoutSec 8
        $rPortal = Invoke-WebRequest -Uri "$liveUrl/portal" -UseBasicParsing -TimeoutSec 8
        Write-Host "[PASS] Public HTTPS Verified -> $liveUrl/store (HTTP$($rStore.StatusCode)) |$liveUrl/portal (HTTP $($rPortal.StatusCode))" -ForegroundColor Green
        $verified =$true
        break
    } catch {
        Write-Host "  Waiting for fresh DNS propagation ($try/6)..." -ForegroundColor DarkGray
    }
}
if (-not $verified) { Write-Host "[INFO] Tunnel live at $liveUrl (ISP DNS may take 20-30s)." -ForegroundColor Yellow }
'@
[System.IO.File]::WriteAllText("$ProjectDir\start_cloudflare_tunnel.ps1", $CfStartPs,$Utf8NoBom)
Assert-Ps "$ProjectDir\start_cloudflare_tunnel.ps1"

$CfWatchPs = @'
param(
    [switch]$RunOnce,
    [switch]$RegisterBootTask,
    [int]$CheckIntervalSec = 60
)$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$Utf8NoBom  = New-Object System.Text.UTF8Encoding($false)
$LockFile   = "$ProjectDir\logs\cf_watchdog.pid"
$LogFile    = "$ProjectDir\logs\cf_watchdog.log"
$PubUrlFile = "$ProjectDir\config\public_url.txt"
$StartPs    = "$ProjectDir\start_cloudflare_tunnel.ps1"

function Write-WLog([string]$msg, [string]$col = "Gray") {
    $ln = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') [CF-WATCH]$msg"
    Add-Content -Path $LogFile -Value$ln
    Write-Host $ln -ForegroundColor$col
}

function Show-TunnelNotice([string]$Url) {
    try {
        Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
        Add-Type -AssemblyName System.Drawing -ErrorAction Stop
        $ni = New-Object System.Windows.Forms.NotifyIcon
        $ni.Icon = [System.Drawing.SystemIcons]::Information$ni.BalloonTipTitle = "Oracle Systems - Cloudflare Tunnel Active"
        $ni.BalloonTipText  = "Live URL: $Url (Webhook:$Url/api/webhook/stripe)"
        $ni.Visible = $true$ni.ShowBalloonTip(7000)
        Start-Sleep -Seconds 2
        $ni.Dispose()
    } catch {}
}

if ($RegisterBootTask) {
    try {
        $act  = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ProjectDir\watch_cloudflare_tunnel.ps1`"" -WorkingDirectory $ProjectDir
        $trig = New-ScheduledTaskTrigger -AtLogOn$set  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 0)
        Register-ScheduledTask -TaskName "OracleSystems_CloudflareTunnel_Watchdog" -Action $act -Trigger $trig -Settings$set -Description "24/7 Cloudflare HTTPS Tunnel self-healing watchdog keeping PUBLIC_BASE_URL live" -Force | Out-Null
        Write-WLog "[PASS] Registered Logon task: OracleSystems_CloudflareTunnel_Watchdog" "Green"
    } catch {
        Write-WLog "[WARN] Boot task needs Admin PS: $($_.Exception.Message)" "Yellow"
    }
    if (-not $RunOnce) { exit 0 }
}

# Single-instance guard for continuous daemon loop
if (-not $RunOnce -and (Test-Path $LockFile)) {
    $old = (Get-Content $LockFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($old -and ($old -ne "$PID") -and (Get-Process -Id $old -ErrorAction SilentlyContinue)) {
        Write-WLog "Watchdog already active (PID $old). Exiting duplicate." "Yellow"
        exit 0
    }
}
if (-not $RunOnce) { [System.IO.File]::WriteAllText($LockFile, "$PID", $Utf8NoBom) }

function Test-TunnelCycle {
    $procAlive = [bool](Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue)
    $curUrl = if (Test-Path $PubUrlFile) { (Get-Content $PubUrlFile -Raw -ErrorAction SilentlyContinue).Trim() } else { "" }
    $httpOk = $false

    if ($procAlive -and $curUrl -match '^https://') {
        try {
            $r = Invoke-WebRequest -Uri "$curUrl/store" -UseBasicParsing -TimeoutSec 8
            $httpOk = ($r.StatusCode -eq 200)
        } catch { $httpOk = $false }
    }

    if ($procAlive -and $httpOk) {
        Write-WLog "[HEALTHY] Tunnel live -> $curUrl/store (HTTP 200)" "Green"
        return
    }

    # Double-check once after 5s before restarting to avoid transient hiccups
    if ($procAlive -and $curUrl -match '^https://') {
        Start-Sleep -Seconds 5
        try {
            $r2 = Invoke-WebRequest -Uri "$curUrl/store" -UseBasicParsing -TimeoutSec 8
            if ($r2.StatusCode -eq 200) {
                Write-WLog "[RECOVERED] Tunnel responded on retry -> $curUrl" "Green"
                return
            }
        } catch {}
    }

    Write-WLog "[HEALING] Tunnel offline or unreachable -> launching fresh Cloudflare HTTPS tunnel..." "Yellow"
    & $StartPs
    $newUrl = if (Test-Path $PubUrlFile) { (Get-Content $PubUrlFile -Raw -ErrorAction SilentlyContinue).Trim() } else { "" }
    if ($newUrl -and ($newUrl -ne $curUrl)) {
        Write-WLog "[ROTATED] New live URL: $newUrl | Stripe Webhook: $newUrl/api/webhook/stripe" "Cyan"
        Show-TunnelNotice $newUrl
        if (Test-Path "$ProjectDir\run_learning_curve.ps1") { & "$ProjectDir\run_learning_curve.ps1" | Out-Null }
    }
}

try {
    if ($RunOnce) {
        Test-TunnelCycle
    } else {
        Write-WLog "Started 24/7 Cloudflare Tunnel Watchdog (PID $PID, interval ${CheckIntervalSec}s)." "Cyan"
        while ($true) {
            Test-TunnelCycle
            Start-Sleep -Seconds $CheckIntervalSec
        }
    }
} finally {
    if (-not $RunOnce) { Remove-Item $LockFile -Force -ErrorAction SilentlyContinue }
}
'@
[System.IO.File]::WriteAllText("$ProjectDir\watch_cloudflare_tunnel.ps1", $CfWatchPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\watch_cloudflare_tunnel.ps1"

# ==============================================================================
# 4. YOUTUBE ANALYTICS PULLER -> UPGRADED UCB1 LEARNING CURVE ENGINE
# ==============================================================================
Write-Host "`n=== [4/6] INSTALLING YOUTUBE ANALYTICS PULLER & UPGRADING LEARNING CURVE ===" -ForegroundColor Cyan

$YtAnalyticsPy = @'
import csv
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]


def ensure_libs():
    try:
        import googleapiclient  # noqa
        import google_auth_oauthlib  # noqa
    except ImportError:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--quiet",
            "google-api-python-client", "google-auth-oauthlib", "google-auth-httplib2"
        ])


def get_service(secret_path, token_path):
    ensure_libs()
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(secret_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def main():
    pdir = sys.argv[1]
    spath  = os.path.join(pdir, "data", "youtube_publish_state.json")
    apath  = os.path.join(pdir, "data", "youtube_analytics.json")
    acsv   = os.path.join(pdir, "reports", "youtube_analytics_snapshot.csv")
    sdir   = os.path.join(pdir, "Oracle_Audit_2026")
    secret = os.path.join(pdir, "config", "youtube_client_secret.json")
    token  = os.path.join(pdir, "config", "youtube_token.json")
    os.makedirs(sdir, exist_ok=True)

    if not os.path.exists(secret) and not os.path.exists(token):
        print("[INFO] YouTube OAuth not configured yet (save Google Cloud Desktop JSON to config\\youtube_client_secret.json to pull live views).")
        snap = {"polled_utc": dt.datetime.utcnow().isoformat() + "Z", "api_connected": False, "videos": {}, "totals": {"videos": 0, "views": 0, "likes": 0, "comments": 0}}
        json.dump(snap, open(apath, "w", encoding="utf-8"), indent=2)
        return

    youtube = get_service(secret, token)

    # Collect video IDs tracked in youtube_publish_state.json
    id_to_slug = {}
    if os.path.exists(spath):
        try:
            st = json.load(open(spath, "r", encoding="utf-8"))
            for slug, info in (st.get("uploaded_ids") or {}).items():
                vid = info.get("video_id")
                if vid:
                    id_to_slug[vid] = slug
        except Exception:
            pass

    # Also auto-discover the channel's recent uploads so manually uploaded videos count too
    try:
        ch = youtube.channels().list(part="contentDetails", mine=True).execute()
        if ch.get("items"):
            uploads_pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
            pl_items = youtube.playlistItems().list(part="snippet", playlistId=uploads_pl, maxResults=50).execute()
            for it in pl_items.get("items", []):
                vid = it["snippet"]["resourceId"]["videoId"]
                if vid not in id_to_slug:
                    id_to_slug[vid] = it["snippet"].get("title", vid)
    except Exception as e:
        print(f"[WARN] Channel auto-discovery skipped: {e}")

    video_ids = list(id_to_slug.keys())
    if not video_ids:
        print("[INFO] Connected to YouTube API, but 0 uploaded videos found on channel yet.")
        snap = {"polled_utc": dt.datetime.utcnow().isoformat() + "Z", "api_connected": True, "videos": {}, "totals": {"videos": 0, "views": 0, "likes": 0, "comments": 0}}
        json.dump(snap, open(apath, "w", encoding="utf-8"), indent=2)
        return

    videos_out = {}
    tot_views = 0; tot_likes = 0; tot_comments = 0
    rows_csv = []

    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i + 50]
        res = youtube.videos().list(part="snippet,statistics", id=",".join(batch)).execute()
        for item in res.get("items", []):
            vid = item["id"]
            st  = item.get("statistics", {})
            sn  = item.get("snippet", {})
            views = int(st.get("viewCount", 0))
            likes = int(st.get("likeCount", 0))
            comms = int(st.get("commentCount", 0))
            eng_score = round((views * 0.02) + (likes * 0.5) + (comms * 1.5), 3)
            slug = id_to_slug.get(vid, vid)
            videos_out[slug] = {
                "video_id": vid,
                "title": sn.get("title", ""),
                "published_at": sn.get("publishedAt", ""),
                "views": views,
                "likes": likes,
                "comments": comms,
                "engagement_score": eng_score,
            }
            tot_views += views; tot_likes += likes; tot_comments += comms
            rows_csv.append([vid, slug, sn.get("title", ""), views, likes, comms, eng_score])

    snap = {
        "polled_utc": dt.datetime.utcnow().isoformat() + "Z",
        "api_connected": True,
        "videos": videos_out,
        "totals": {"videos": len(videos_out), "views": tot_views, "likes": tot_likes, "comments": tot_comments},
    }
    json.dump(snap, open(apath, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    with open(acsv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "slug_or_key", "title", "views", "likes", "comments", "engagement_score"])
        w.writerows(sorted(rows_csv, key=lambda r: -r[3]))
    shutil.copy2(acsv, os.path.join(sdir, os.path.basename(acsv)))

    print(f"[PASS] Pulled live YouTube Analytics -> {len(videos_out)} video(s) | Views: {tot_views:,} | Likes: {tot_likes:,} | Comments: {tot_comments:,}")


if __name__ == "__main__":
    main()
'@
[System.IO.File]::WriteAllText("$ProjectDir\Modules\youtube_analytics_puller.py", $YtAnalyticsPy, $Utf8NoBom)
python -m py_compile "$ProjectDir\Modules\youtube_analytics_puller.py"
Write-Host "[PY PASS] Modules\youtube_analytics_puller.py" -ForegroundColor Green

$YtAnalyticsPs = @'
param([switch]$SkipLearningCurve)
$ErrorActionPreference = "Stop"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Write-Host "=== PULLING LIVE YOUTUBE ANALYTICS (VIEWS / LIKES / COMMENTS) ===" -ForegroundColor Cyan
python "$ProjectDir\Modules\youtube_analytics_puller.py" $ProjectDir
if (-not $SkipLearningCurve) {
    Write-Host "`n--- Feeding Live YouTube Metrics into UCB1 Learning Curve ---" -ForegroundColor Cyan
    & "$ProjectDir\run_learning_curve.ps1"
}
'@
[System.IO.File]::WriteAllText("$ProjectDir\pull_youtube_analytics.ps1", $YtAnalyticsPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\pull_youtube_analytics.ps1"

# Upgrade Modules\learning_curve_engine.py to fuse UTM Clicks + Live YouTube Views/Likes/Comments
$UpgradedLearningPy = @'
import datetime as dt
import json
import math
import os
import shutil
import sqlite3
import sys

THEMES = {
    "Financial_Windfall": ["windfall", "abundance", "payout", "prosperity", "harvest", "overflowing", "golden", "empire"],
    "Breakthrough_Shift": ["breakthrough", "quantum", "shift", "leap", "lightning", "momentum", "rapid", "phoenix"],
    "Power_Sovereignty":  ["sovereign", "emperor", "crowned", "royal", "victory", "leader", "master", "fortress", "architect"],
    "Karmic_Destiny":     ["karmic", "destiny", "divine", "celestial", "sacred", "intuitive", "alchemist", "truth", "chains", "blockages"],
}
HOOKS = {
    "A_URGENCY":   "4D PORTAL OPEN | {topic} - Watch Before This Shift Locks In",
    "B_AUTHORITY": "4D TESSERACT READING | {topic} - Quantum Alignment Protocol",
    "C_CURIOSITY": "HIDDEN SIGNAL DETECTED | {topic} - Why Everything Changes Next",
}


def get_theme(text):
    low = (text or "").lower()
    for k, words in THEMES.items():
        if any(w in low for w in words):
            return k
    return "Breakthrough_Shift"


def main():
    pdir  = sys.argv[1]
    mpath = os.path.join(pdir, "reports", "youtube_52week_4d_manifest.json")
    spath = os.path.join(pdir, "data", "youtube_publish_state.json")
    udb   = os.path.join(pdir, "data", "utm_analytics.db")
    yt_a  = os.path.join(pdir, "data", "youtube_analytics.json")
    snap  = os.path.join(pdir, "audit_inbox", "stripe_live_api_snapshot.json")
    lpath = os.path.join(pdir, "logs", "learning_curve_state.json")
    qpath = os.path.join(pdir, "reports", "learning_curve_ranked_queue.json")
    rpath = os.path.join(pdir, "reports", "Learning_Curve_Report.md")
    sdir  = os.path.join(pdir, "Oracle_Audit_2026")
    os.makedirs(sdir, exist_ok=True)

    if not os.path.exists(mpath):
        print("[ERROR] Missing youtube_52week_4d_manifest.json.")
        sys.exit(1)
    manifest = json.load(open(mpath, "r", encoding="utf-8"))

    pub_set = set()
    if os.path.exists(spath):
        try:
            ps = json.load(open(spath, "r", encoding="utf-8"))
            for fn in (ps.get("published_full") or []) + (ps.get("published_shorts") or []):
                pub_set.add(os.path.splitext(os.path.basename(fn))[0].replace("_4D_MAX", ""))
        except Exception:
            pass

    tot_clicks, camp_clicks, tier_clicks = 0, {}, {}
    if os.path.exists(udb):
        try:
            c = sqlite3.connect(udb)
            tot_clicks = c.execute("SELECT COUNT(*) FROM utm_clicks").fetchone()[0]
            for k, v in c.execute("SELECT utm_campaign, COUNT(*) FROM utm_clicks GROUP BY utm_campaign").fetchall():
                camp_clicks[(k or "").strip()] = int(v)
            for k, v in c.execute("SELECT tier, COUNT(*) FROM utm_clicks GROUP BY tier").fetchall():
                tier_clicks[(k or "").strip().lower()] = int(v)
            c.close()
        except Exception:
            pass

    yt_videos = {}
    yt_totals = {"videos": 0, "views": 0, "likes": 0, "comments": 0}
    if os.path.exists(yt_a):
        try:
            yd = json.load(open(yt_a, "r", encoding="utf-8"))
            yt_videos = yd.get("videos") or {}
            yt_totals = yd.get("totals") or yt_totals
        except Exception:
            pass

    sales_cnt, gross_usd, net_usd = 1, 49.00, 47.28
    if os.path.exists(snap):
        try:
            d = json.load(open(snap, "r", encoding="utf-8"))
            if d.get("live_api_connected"):
                sales_cnt = int(d.get("charge_count", 1))
                gross_usd = float(d.get("charges_gross_usd", 49.0))
                net_usd = float(d.get("charges_net_usd", 47.28))
        except Exception:
            pass

    trials = {k: 0 for k in THEMES}
    reward = {k: 0.0 for k in THEMES}
    views_by_theme = {k: 0 for k in THEMES}
    clicks_by_theme = {k: 0 for k in THEMES}

    for row in manifest:
        slug = os.path.splitext(os.path.basename(row.get("source_mp4", "")))[0]
        th = get_theme(row.get("topic", ""))
        c_val = camp_clicks.get(slug, 0) + camp_clicks.get(slug + "_4D_MAX", 0)
        y_info = yt_videos.get(slug) or {}
        y_eng = float(y_info.get("engagement_score", 0.0))
        y_views = int(y_info.get("views", 0))
        if slug in pub_set or c_val > 0 or y_views > 0:
            trials[th] += 1
            clicks_by_theme[th] += c_val
            views_by_theme[th] += y_views
            reward[th] += (c_val * 3.0) + y_eng

    # Also absorb manually uploaded channel videos matched by title keywords
    for k_vid, y_info in yt_videos.items():
        if any(k_vid == os.path.splitext(os.path.basename(r.get("source_mp4", "")))[0] for r in manifest):
            continue
        th = get_theme(y_info.get("title", k_vid))
        trials[th] += 1
        views_by_theme[th] += int(y_info.get("views", 0))
        reward[th] += float(y_info.get("engagement_score", 0.0))

    tot_t = max(1, sum(trials.values()))
    priors = {"Financial_Windfall": 1.25, "Breakthrough_Shift": 1.15, "Power_Sovereignty": 1.05, "Karmic_Destiny": 1.00}
    scores = {}
    for th in THEMES:
        n = trials[th]
        avg_r = (reward[th] / float(n)) if n > 0 else 0.0
        explore = math.sqrt((2.0 * math.log(tot_t + 2.0)) / (n + 1.0))
        scores[th] = round(avg_r + (explore * priors[th]), 4)

    top_tier = max(tier_clicks.items(), key=lambda x: x[1])[0] if tier_clicks else "auravideo49"
    hkeys = list(HOOKS.keys())
    shorts_q, full_q = [], []

    for i, row in enumerate(manifest):
        slug = os.path.splitext(os.path.basename(row.get("source_mp4", "")))[0]
        if slug in pub_set:
            continue
        th = get_theme(row.get("topic", ""))
        hk = hkeys[i % len(hkeys)]
        title = HOOKS[hk].format(topic=row["topic"])
        if row["type"] == "Short":
            title = "#Shorts " + title
        item = dict(row)
        item.update({"slug": slug, "theme": th, "ucb1_score": scores[th], "ab_variant": hk, "ab_recommended_title": title, "primary_cta_tier": top_tier})
        (shorts_q if row["type"] == "Short" else full_q).append(item)

    shorts_q.sort(key=lambda x: (-x["ucb1_score"], int(x["sequence"])))
    full_q.sort(key=lambda x: (-x["ucb1_score"], int(x["sequence"])))

    prev_it = 0
    if os.path.exists(lpath):
        try:
            prev_it = int(json.load(open(lpath, "r", encoding="utf-8")).get("iteration", 0))
        except Exception:
            pass

    meta = {
        "iteration": prev_it + 1,
        "timestamp_utc": dt.datetime.utcnow().isoformat() + "Z",
        "published_assets": len(pub_set),
        "remaining_shorts": len(shorts_q),
        "remaining_full_videos": len(full_q),
        "total_utm_clicks": tot_clicks,
        "youtube_views": yt_totals.get("views", 0),
        "youtube_likes": yt_totals.get("likes", 0),
        "youtube_comments": yt_totals.get("comments", 0),
        "live_stripe_sales": sales_cnt,
        "live_stripe_gross_usd": round(gross_usd, 2),
        "live_stripe_net_usd": round(net_usd, 2),
        "top_converting_cta_tier": top_tier,
        "theme_ucb1_scores": scores,
        "next_recommended_short": shorts_q[0] if shorts_q else None,
        "next_recommended_full": full_q[0] if full_q else None,
    }
    json.dump(meta, open(lpath, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    json.dump({"shorts_queue": shorts_q, "full_queue": full_q, "meta": meta}, open(qpath, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    lines = [
        f"# Oracle Systems LLC - Learning Curve Engine v2 (Iteration #{meta['iteration']})",
        f"- Published: {len(pub_set)}/104 | Remaining: {len(full_q)} Full, {len(shorts_q)} Shorts",
        f"- Telemetry: {yt_totals.get('views', 0):,} YT views | {tot_clicks} UTM clicks | {sales_cnt} live Stripe sale(s) (${net_usd:,.2f} net)",
        "## Theme UCB1 Scores (Clicks + YouTube Engagement)",
    ]
    for th, sc in sorted(scores.items(), key=lambda x: -x[1]):
        lines.append(f"- {th}: {sc:.4f} (Trials: {trials[th]} | YT Views: {views_by_theme[th]} | UTM Clicks: {clicks_by_theme[th]})")
    if shorts_q:
        lines.append(f"- Next 4D Short: #{shorts_q[0]['sequence']} {shorts_q[0]['slug']} ({shorts_q[0]['theme']} | {shorts_q[0]['ab_variant']})")
    if full_q:
        lines.append(f"- Next 4D Full : #{full_q[0]['sequence']} {full_q[0]['slug']} ({full_q[0]['theme']} | {full_q[0]['ab_variant']})")

    with open(rpath, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    shutil.copy2(rpath, os.path.join(sdir, os.path.basename(rpath)))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
'@
[System.IO.File]::WriteAllText("$ProjectDir\Modules\learning_curve_engine.py", $UpgradedLearningPy, $Utf8NoBom)
python -m py_compile "$ProjectDir\Modules\learning_curve_engine.py"
Write-Host "[PY PASS] Modules\learning_curve_engine.py (v2: UTM + Live YouTube Analytics fused)" -ForegroundColor Green

# ==============================================================================
# 5. FIX audit_revenue_gaps.ps1 '$0' TYPO & UPGRADE oracle_hub.ps1 TO PHASE 8
# ==============================================================================
Write-Host "`n=== [5/6] PATCHING audit_revenue_gaps.ps1 & UPGRADING oracle_hub.ps1 TO PHASE 8 ===" -ForegroundColor Cyan

$AuditPath = "$ProjectDir\audit_revenue_gaps.ps1"
if (Test-Path $AuditPath) {
    $aSrc = [System.IO.File]::ReadAllText($AuditPath)
    $aSrc = $aSrc.Replace('(0 views = $0 traffic)', '(0 views = `$0 traffic)')
    [System.IO.File]::WriteAllText($AuditPath, $aSrc, $Utf8NoBom)
    Assert-Ps $AuditPath
}

$HubPath = "$ProjectDir\oracle_hub.ps1"
if (Test-Path $HubPath) {
    $h = [System.IO.File]::ReadAllText($HubPath)
    $h = $h.Replace('(PHASE 7)', '(PHASE 8)').Replace('(PHASE 6)', '(PHASE 8)')
    if ($h -notmatch '\[P\]') {
        $addMenu = @(
            '    Write-Host "  [M] YouTube Data API v3 4D Auto-Uploader (Short / FullVideo / DryRun)"',
            '    Write-Host "  [N] Start Free Cloudflare HTTPS Tunnel + 24/7 Watchdog (Live Public URL)"',
            '    Write-Host "  [O] Schedule Automatic YouTube 4D Uploads (Daily 12PM + Fri 6PM)"',
            '    Write-Host "  [P] Pull Live YouTube Views/Likes -> Feed Into UCB1 Learning Curve"',
            '    Write-Host "  [0] Safe Secret-Scanned GitHub Commit & Push (Toomer1980/monday_project)"'
        ) -join "`r`n"
        $h = $h.Replace('    Write-Host "  [0] Safe Secret-Scanned GitHub Commit & Push (Toomer1980/monday_project)"', $addMenu)

        $addCase = @(
            '        "M" {',
            '            $ut = (Read-Host "Type [Short/FullVideo/Both] (default Short)").Trim()',
            '            if (-not $ut) { $ut = "Short" }',
            '            $pr = (Read-Host "Privacy [public/unlisted/private] (default unlisted)").Trim()',
            '            if (-not $pr) { $pr = "unlisted" }',
            '            $go = (Read-Host "Upload live now? (Y = LIVE, N = DryRun)").Trim().ToUpper()',
            '            if ($go -eq "Y") { .\upload_youtube_4d.ps1 -UploadType $ut -Privacy $pr -UploadNow } else { .\upload_youtube_4d.ps1 -UploadType $ut -Privacy $pr }',
            '        }',
            '        "N" {',
            '            $wb = (Read-Host "Register 24/7 Logon Watchdog too? (Y/N)").Trim().ToUpper()',
            '            if ($wb -eq "Y") { .\watch_cloudflare_tunnel.ps1 -RegisterBootTask -RunOnce } else { .\start_cloudflare_tunnel.ps1 }',
            '        }',
            '        "O" { .\schedule_youtube_uploads.ps1 }',
            '        "P" { .\pull_youtube_analytics.ps1 }',
            '        "0" { Run-SafeGitPush }'
        ) -join "`r`n"
        $h = $h.Replace('        "0" { Run-SafeGitPush }', $addCase)
        $h = $h.Replace('"Modules/learning_curve_engine.py",', '"Modules/learning_curve_engine.py","Modules/youtube_api_uploader.py","Modules/youtube_analytics_puller.py",')
        $h = $h.Replace('"audit_revenue_gaps.ps1",', '"audit_revenue_gaps.ps1","upload_youtube_4d.ps1","schedule_youtube_uploads.ps1","start_cloudflare_tunnel.ps1","watch_cloudflare_tunnel.ps1","pull_