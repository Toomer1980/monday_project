<#
.SYNOPSIS
    Installs SovereignCore GitHub Portfolio Suite v2 into C:\Users\toome\GitHub_Portfolio\automation
    and registers a boot-persistent, self-healing Windows Scheduled Task (Logon + Every 4 Hours).
#>
[CmdletBinding()]
param(
    [ValidateSet("public", "private")]
    [string]$Visibility = "public",
    [switch]$SkipInitialDeploy
)

$ErrorActionPreference = "Stop"
$AutoDir = "C:\Users\toome\GitHub_Portfolio\automation"
New-Item -ItemType Directory -Force -Path $AutoDir | Out-Null

foreach ($name in @("01_Deploy_GitHub_Portfolio_v2.ps1", "02_SovereignGit_SelfHeal_Daemon_v2.ps1")) {
    $src = Join-Path $PSScriptRoot $name
    if (-not (Test-Path $src)) {
        Write-Host "[ERROR] Missing $src - extract the ZIP first so all 3 scripts are in the same folder." -ForegroundColor Red
        exit 1
    }
    Copy-Item -Path $src -Destination (Join-Path $AutoDir $name) -Force
}

$DeployPath = Join-Path $AutoDir "01_Deploy_GitHub_Portfolio_v2.ps1"
$DaemonPath = Join-Path $AutoDir "02_SovereignGit_SelfHeal_Daemon_v2.ps1"

if (-not $SkipInitialDeploy) {
    Write-Host ""
    Write-Host "[STEP 1/2] Launching initial 7-Repo GitHub Portfolio Creation and Population..." -ForegroundColor Cyan
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $DeployPath -Visibility $Visibility
}

Write-Host ""
Write-Host "[STEP 2/2] Registering Windows Scheduled Task 'SovereignCore_GitHub_SelfHeal'..." -ForegroundColor Cyan
$TaskName  = "SovereignCore_GitHub_SelfHeal"
$Action    = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$DaemonPath`" -RunOnce"
$TrigLogon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$TrigLoop  = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours 4) -RepetitionDuration (New-TimeSpan -Days 3650)
$Settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger @($TrigLogon, $TrigLoop) -Settings $Settings -Force | Out-Null

Write-Host ""
Write-Host "==========================================================================" -ForegroundColor Green
Write-Host "  AUTONOMOUS GITHUB MAINTENANCE ARMED AND ACTIVE (7 REPOSITORIES)" -ForegroundColor Green
Write-Host "  Scheduled Task: $TaskName (Runs on Logon + Every 4 Hours)" -ForegroundColor Cyan
Write-Host "  Permanent Scripts: $AutoDir" -ForegroundColor Cyan
Write-Host "  Live Portfolio: https://github.com/Toomer1980" -ForegroundColor Cyan
Write-Host "==========================================================================" -ForegroundColor Green
