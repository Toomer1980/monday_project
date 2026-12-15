param(
    [switch]$NoBrowser
)

$ErrorActionPreference = "Continue"
$Root = "C:\Users\toome\OneDrive\Desktop\SovereignCore"
$PywFull = "C:\Users\toome\AppData\Local\Programs\Python\Python311\pythonw.exe"
$LogFile = Join-Path $Root "logs\clutch_tiktok_all.log"

Set-Location -Path $Root
if (-not (Test-Path "logs")) { New-Item -ItemType Directory -Path "logs" | Out-Null }
Start-Transcript -Path $LogFile -Append | Out-Null

Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host " ORACLE SYSTEMS // ALL-IN-ONE CLUTCH, TIKTOK SHOP & PRINTIFY RUNNER" -ForegroundColor Cyan
Write-Host "==========================================================================" -ForegroundColor Cyan

# A. Fix SovereignCore_LocalWatchdog (Battery-Safe Settings -> ExitCode 0)
Write-Host "`n[WATCHDOG] Hardening & testing SovereignCore_LocalWatchdog..." -ForegroundColor Yellow
$wdAct = New-ScheduledTaskAction -Execute $PywFull -Argument "`"$Root\modules\local_watchdog_8010.py`"" -WorkingDirectory $Root
$wdTrg = @(
    (New-ScheduledTaskTrigger -AtStartup),
    (New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5))
)
$wdSet = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 2)

Register-ScheduledTask -TaskName "SovereignCore_LocalWatchdog" -Action $wdAct -Trigger $wdTrg -Settings $wdSet -Force | Out-Null
Start-ScheduledTask -TaskName "SovereignCore_LocalWatchdog"
Start-Sleep -Seconds 4
Get-ScheduledTaskInfo -TaskName "SovereignCore_LocalWatchdog" |
    Select-Object TaskName, LastRunTime, LastTaskResult, NextRunTime |
    Format-Table -AutoSize

# B. Run 5-Step Verification, Printify Sync & Lead Importer
python "$Root\modules\run_clutch_tiktok_all.py"

# C. Open File Explorer to TikTok XLSX + Launch Exact Authenticated Browser Tabs
$xlsxPath = Join-Path $Root "deliverables\TikTok_Official_Template_READY.xlsx"
if (-not $NoBrowser) {
    Write-Host "`n[OPENING BROWSER PORTALS & FILE EXPLORER]" -ForegroundColor Cyan
    if (Test-Path $xlsxPath) {
        Start-Process explorer.exe -ArgumentList "/select,`"$xlsxPath`""
    }
    Start-Process "https://seller-us.tiktok.com/product/listing?shop_region=US&step=2"
    Start-Process "https://seller-us.tiktok.com/logistics/shipping"
    Start-Process "https://printify.com/app/store/settings"
    Start-Process "https://clutch.co/agencies/video-production"
    Start-Process "https://app.apollo.io/"
}

Write-Host "`n==========================================================================" -ForegroundColor Green
Write-Host " QUICK COPY-PASTE REFERENCE FOR YOUR OPEN BROWSER TABS" -ForegroundColor Green
Write-Host "==========================================================================" -ForegroundColor Green
Write-Host "  1. TikTok Bulk Upload File : $xlsxPath"
Write-Host "  2. Printify US Warehouse   : 4005 Campus Drive, Fort Worth, TX 76119"
Write-Host "  3. TikTok Shipping Mode    : Seller Shipping | Flat Standard US = `$5.79"
Write-Host "  4. Printify Auto-Approval  : Store Settings -> Order approval -> Automatically in 1 hour"
Write-Host "  5. Apollo/Clutch CSV Drop  : $Root\data\lead_imports\ (then double-click Run_Clutch_TikTok_All.cmd)"
Write-Host "==========================================================================" -ForegroundColor Green

Stop-Transcript | Out-Null
Read-Host "Press Enter to close this window"
