[CmdletBinding()]
param(
    [int]$PollSeconds = 5,
    [string]$SovereignRoot = "C:\Users\toome\Desktop\SovereignCore"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RootDir      = Join-Path $SovereignRoot "Talent_Launch_2026"
$LauncherPath = Join-Path $SovereignRoot "Launch-TalentProduction.ps1"
$Telemetry    = Join-Path $RootDir "08_LOGS_TELEMETRY\TalentLaunch_Telemetry.json"

$WatchDirs = @(
    (Join-Path $RootDir "02_LIVE_CAMERA_HEADSHOTS"),
    (Join-Path $RootDir "03_CENTRAL_CASTING_PHOTOS"),
    (Join-Path $RootDir "04_SELFTAPE_RAW")
)

function Get-FolderSignature {
    $parts = @()
    foreach ($dir in $WatchDirs) {
        if (Test-Path $dir) {
            $files = Get-ChildItem -Path $dir -File -ErrorAction SilentlyContinue | Sort-Object Name
            foreach ($f in $files) {
                $parts += "$($f.FullName)|$($f.Length)|$($f.LastWriteTimeUtc.Ticks)"
            }
        }
    }
    return ($parts -join ";")
}

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " SOVEREIGNCORE AUTONOMOUS ASSET WATCHER (Ctrl+C to stop)" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "Drop real-camera photos or self-tapes into:" -ForegroundColor Gray
foreach ($d in $WatchDirs) { Write-Host "  -> $d" -ForegroundColor White }

$LastSig = Get-FolderSignature
while ($true) {
    Start-Sleep -Seconds $PollSeconds
    $NowSig = Get-FolderSignature
    if ($NowSig -ne $LastSig) {
        Write-Host ""
        Write-Host "[DETECTED] New or updated talent asset detected! Waiting 3s for file copy finish..." -ForegroundColor Yellow
        Start-Sleep -Seconds 3
        $LastSig = Get-FolderSignature

        & powershell.exe -ExecutionPolicy Bypass -File $LauncherPath -Mode Auto -NoBrowser
        if (Test-Path $Telemetry) {
            $t = Get-Content -Path $Telemetry -Raw | ConvertFrom-Json
            Write-Host "[STATUS] Readiness: $($t.readiness_score_pct)% | Mode: $($t.mode) | Live Ready: $($t.ready_for_live_launch)" -ForegroundColor Cyan
            if ($t.ready_for_live_launch -eq $true) {
                Write-Host "======================================================================" -ForegroundColor Green
                Write-Host " 100% READY FOR LIVE LAUNCH! Staging verified drafts and opening HUD." -ForegroundColor Green
                Write-Host " Double-click Talent_3_LiveLaunch on Monday 9:00-11:00 AM EST to send." -ForegroundColor Green
                Write-Host "======================================================================" -ForegroundColor Green
                & powershell.exe -ExecutionPolicy Bypass -File $LauncherPath -Mode Stage
            }
        }
    }
}