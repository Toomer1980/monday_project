[CmdletBinding()]
param(
    [ValidateSet("Auto", "Test", "Stage", "Live")]
    [string]$Mode = "Auto",
    [switch]$ConfirmLive,
    [switch]$AllowBlackoutOverride,
    [switch]$SkipRclone,
    [switch]$NoBrowser,
    [string]$SovereignRoot = "C:\Users\toome\Desktop\SovereignCore",
    [string]$RcloneRemote  = "gdrive:Oracle_Audit_2026/talent_portfolio"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RootDir      = Join-Path $SovereignRoot "Talent_Launch_2026"
$PyEnginePath = Join-Path $RootDir "talent_prod_engine.py"
$ProbeWav     = Join-Path $RootDir "08_LOGS_TELEMETRY\selftest_probe.wav"
$DashPath     = Join-Path $RootDir "06_SUBMISSION_PACKETS\SovereignCore_Talent_Dashboard.html"
$EnvPath      = Join-Path $SovereignRoot ".env"

Set-Location $SovereignRoot

# Auto-load GMAIL_APP_PASSWORD for non-interactive Scheduled Task runs
if ([string]::IsNullOrWhiteSpace($env:GMAIL_APP_PASSWORD)) {
    $uPw = [Environment]::GetEnvironmentVariable("GMAIL_APP_PASSWORD", "User")
    if (-not [string]::IsNullOrWhiteSpace($uPw)) {
        $env:GMAIL_APP_PASSWORD = $uPw.Replace(" ", "").Trim()
    } elseif (Test-Path $EnvPath) {
        $m = Get-Content -Path $EnvPath | Where-Object { $_ -match '^\s*GMAIL_APP_PASSWORD\s*=' } | Select-Object -First 1
        if ($m) { $env:GMAIL_APP_PASSWORD = ($m -split '=', 2)[1].Trim().Trim('"').Trim("'").Replace(" ", "") }
    }
}

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " SOVEREIGNCORE TALENT ENGINE | MODE: $($Mode.ToUpper()) | DIR: $SovereignRoot" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$PyCmd = Get-Command python -ErrorAction SilentlyContinue
$PyExe = if ($null -ne $PyCmd) { $PyCmd.Source } else { "C:\Users\toome\AppData\Local\Programs\Python\Python311\python.exe" }

& $PyExe -m py_compile $PyEnginePath
if ($LASTEXITCODE -ne 0) { throw "Python syntax check failed." }

if (-not (Test-Path $ProbeWav)) {
    try {
        Add-Type -AssemblyName System.Speech
        $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
        $synth.SetOutputToWaveFile($ProbeWav)
        $synth.Speak("Sovereign Core talent audio transcription pipeline verified for Thomas Toomer the second in New York.")
        $synth.Dispose()
    } catch { }
}

$PyArgs = @($PyEnginePath, "--mode", $Mode, "--sovereign-root", $SovereignRoot)
if (Test-Path $ProbeWav)    { $PyArgs += @("--selftest-wav", $ProbeWav) }
if ($ConfirmLive)           { $PyArgs += "--confirm-live" }
if ($AllowBlackoutOverride) { $PyArgs += "--allow-blackout-override" }

& $PyExe @PyArgs
$ExitCode = $LASTEXITCODE

if (-not $SkipRclone) {
    $RcloneCmd = Get-Command rclone -ErrorAction SilentlyContinue
    if ($null -ne $RcloneCmd) {
        try {
            & $RcloneCmd.Source copy (Join-Path $RootDir "06_SUBMISSION_PACKETS") "$RcloneRemote/packets" --create-empty-src-dirs
            & $RcloneCmd.Source copy (Join-Path $RootDir "08_LOGS_TELEMETRY") "$RcloneRemote/telemetry" --create-empty-src-dirs
        } catch {
            Write-Host "[SYNC] rclone warning (continuing): $($_.Exception.Message)" -ForegroundColor DarkYellow
        }
    }
}

if (-not $NoBrowser -and (Test-Path $DashPath)) {
    Start-Process $DashPath
}
exit $ExitCode