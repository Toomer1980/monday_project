Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

$TalentRoot   = "C:\Users\toome\Desktop\SovereignCore"
$LaunchDir    = Join-Path $TalentRoot "Talent_Launch_2026"
$ScourPy      = Join-Path $LaunchDir "face_id_scour_thomas.py"
$LauncherPath = Join-Path $TalentRoot "Launch-TalentProduction.ps1"

$rc = Get-Command rclone -ErrorAction SilentlyContinue
if ($null -eq $rc) { throw "rclone not found on PATH." }
$RcloneExe = $rc.Source

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " CONNECTING HOTMAIL / MICROSOFT PERSONAL ONEDRIVE TO RCLONE" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$Remotes = & $RcloneExe listremotes
if ($Remotes -contains "hotmail_onedrive:") {
    Write-Host "[OK] Remote 'hotmail_onedrive:' is already configured." -ForegroundColor Green
} else {
    Write-Host "[ACTION] Launching Microsoft browser sign-in for your Hotmail/OneDrive account..." -ForegroundColor Yellow
    Write-Host "  1. Sign into your Hotmail/Outlook account in the browser tab that opens." -ForegroundColor White
    Write-Host "  2. If rclone prompts for drive type, pick 'onedrive' (OneDrive Personal) and confirm." -ForegroundColor White
    & $RcloneExe config create hotmail_onedrive onedrive
}

Write-Host "[CHECK] Listing top-level folders in hotmail_onedrive: ..." -ForegroundColor Cyan
& $RcloneExe lsd hotmail_onedrive:

Write-Host "[FACE-ID] Running Face-ID scour across Hotmail OneDrive + local drives..." -ForegroundColor Cyan
& python $ScourPy
& powershell.exe -ExecutionPolicy Bypass -File $LauncherPath -Mode Stage

$Gal = Join-Path $LaunchDir "09_THOMAS_VERIFIED_DISCOVERY\Thomas_Verified_Gallery.html"
if (Test-Path $Gal) { Start-Process $Gal }