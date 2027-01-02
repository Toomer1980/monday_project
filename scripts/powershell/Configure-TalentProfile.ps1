Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$SovereignRoot = "C:\Users\toome\Desktop\SovereignCore"
$RootDir       = Join-Path $SovereignRoot "Talent_Launch_2026"
$ConfigPath    = Join-Path $RootDir "talent_config.json"
$LauncherPath  = Join-Path $SovereignRoot "Launch-TalentProduction.ps1"

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " SOVEREIGNCORE TALENT PROFILE WIZARD (Press Enter to keep current)" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$cfg = Get-Content -Path $ConfigPath -Raw | ConvertFrom-Json

function Prompt-Stat {
    param([string]$Label, [string]$Current)
    $val = Read-Host "$Label [Current: $Current]"
    if ([string]::IsNullOrWhiteSpace($val)) { return $Current }
    return $val.Trim()
}

$cfg.actor.height            = Prompt-Stat "Height (e.g. 6'0)"               $cfg.actor.height
$cfg.actor.weight            = Prompt-Stat "Weight (e.g. 200 lbs)"           $cfg.actor.weight
$cfg.actor.suit_size         = Prompt-Stat "Suit Size (e.g. 42R)"            $cfg.actor.suit_size
$cfg.actor.shirt_neck_sleeve = Prompt-Stat "Shirt Neck/Sleeve (16.5 / 34-35)" $cfg.actor.shirt_neck_sleeve
$cfg.actor.waist_inseam      = Prompt-Stat "Waist x Inseam (e.g. 34x32)"     $cfg.actor.waist_inseam
$cfg.actor.shoe_size         = Prompt-Stat "Shoe Size (e.g. 11)"             $cfg.actor.shoe_size
$cfg.actor.casting_links.self_tape_reel_url = Prompt-Stat "Unlisted Self-Tape URL (or Enter to skip)" $cfg.actor.casting_links.self_tape_reel_url

$jsonOut = $cfg | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($ConfigPath, $jsonOut, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "[SAVED] Updated $ConfigPath" -ForegroundColor Green

# Optional: Set Gmail App Password securely for Desktop shortcuts
$setPw = Read-Host "Enter 16-char Google App Password now? (y/N)"
if ($setPw -match '^[Yy]') {
    $sec = Read-Host "Paste 16-char Gmail App Password (hidden)" -AsSecureString
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
        $plain = ([System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)).Replace(" ", "")
        if ($plain.Length -ge 16) {
            $env:GMAIL_APP_PASSWORD = $plain
            [Environment]::SetEnvironmentVariable("GMAIL_APP_PASSWORD", $plain, "User")
            Write-Host "[SAVED] GMAIL_APP_PASSWORD stored in Windows User environment for 1-click LiveLaunch." -ForegroundColor Green
        } else {
            Write-Host "[SKIPPED] Value shorter than 16 chars - not saved." -ForegroundColor Yellow
        }
    } finally {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

$openFolders = Read-Host "Open photo & self-tape drop folders in File Explorer now? (Y/n)"
if ($openFolders -notmatch '^[Nn]') {
    Start-Process explorer.exe (Join-Path $RootDir "02_LIVE_CAMERA_HEADSHOTS")
    Start-Process explorer.exe (Join-Path $RootDir "03_CENTRAL_CASTING_PHOTOS")
    Start-Process explorer.exe (Join-Path $RootDir "04_SELFTAPE_RAW")
}

Write-Host "[EXEC] Refreshing SovereignCore Talent Dashboard..." -ForegroundColor Cyan
& powershell.exe -ExecutionPolicy Bypass -File $LauncherPath -Mode Auto