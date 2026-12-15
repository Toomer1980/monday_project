<#
.SYNOPSIS
    SovereignCore Unified One-Click Autonomous Control, Self-Healing & Batch Streamliner (PS 5.1 / Pure ASCII)
.DESCRIPTION
    Single-instance, RAM-governed master controller for Thomas Toomer II's SovereignCore ecosystem:
      - Discovers and inventories all .bat / .cmd launchers across Desktop, OneDrive, SovereignCore, and LocalAI_Core.
      - Prevents runaway window spam via a global named Mutex lock.
      - Monitors free system RAM (7.82 GB host protection) before starting or restarting services.
      - Autonomously starts, monitors, and self-heals:
          1. Ollama Local LLM Server (port 11434)
          2. SovereignCore Flask-SocketIO HUD Server (flask_server.py / port 5000)
          3. JobHunter 24/7 Inbox Watchdog (Watchdog-JobHunter.ps1)
          4. GitHub Portfolio Self-Heal Task (SovereignCore_GitHub_SelfHeal)
          5. SovereignCore Python Watchdog (watchdog.py)
      - Updates sovereign_state.json and provides a clean single-key Command HUD.
#>
[CmdletBinding()]
param(
    [switch]$Headless,
    [switch]$ScanBatchesOnly
)

$ErrorActionPreference = "Continue"

$CoreRoot    = "C:\Users\toome\Desktop\SovereignCore"
$LocalAIRoot = "C:\Users\toome\LocalAI_Core"
$GitRoot     = "C:\Users\toome\GitHub_Portfolio"
$LogDir      = Join-Path $CoreRoot "logs"
$MasterLog   = Join-Path $LogDir "master_control.log"
$BatchReport = Join-Path $LogDir "batch_inventory.txt"
$StateJson   = Join-Path $CoreRoot "sovereign_state.json"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Write-Utf8NoBom {
    param([string]$Path, [string]$Text)
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Text, $utf8)
}

function Log-Ctrl {
    param([string]$Msg, [string]$Level = "INFO")
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $line = "[$ts] [$Level] $Msg"
    Add-Content -Path $MasterLog -Value $line -ErrorAction SilentlyContinue
    if (-not $Headless) {
        switch ($Level) {
            "OK"    { Write-Host $line -ForegroundColor Green }
            "WARN"  { Write-Host $line -ForegroundColor Yellow }
            "ERR"   { Write-Host $line -ForegroundColor Red }
            default { Write-Host $line -ForegroundColor Cyan }
        }
    }
}

# ==============================================================================
# 1. SINGLE-INSTANCE MUTEX (KILLS RUNAWAY MULTI-WINDOW SPAWNING FOREVER)
# ==============================================================================
$createdNew = $false
$Mutex = New-Object System.Threading.Mutex($true, "Global\SovereignCore_Unified_Control_Mutex", [ref]$createdNew)
if (-not $createdNew -and -not $ScanBatchesOnly) {
    Write-Host "[INFO] SovereignCore Unified Control is already running in another window. Exiting duplicate." -ForegroundColor Yellow
    Start-Sleep -Seconds 3
    exit 0
}

# ==============================================================================
# 2. BATCH FILE DISCOVERY & STREAMLINE INVENTORY
# ==============================================================================
function Invoke-BatchInventory {
    $scanRoots = @(
        "C:\Users\toome\Desktop",
        "C:\Users\toome\OneDrive\Desktop",
        $CoreRoot,
        $LocalAIRoot,
        $GitRoot
    ) | Where-Object { Test-Path $_ }

    $excludeRegex = "\\\.venv\\|\\venv\\|\\node_modules\\|\\\.git\\|\\backups\\|\\Tor Browser\\|\\New folder \(2\)\\|\\PowerShell-7"
    $seen = @{}
    $found = New-Object System.Collections.Generic.List[object]

    foreach ($r in $scanRoots) {
        $items = Get-ChildItem -Path $r -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
            ($_.Extension -eq ".bat" -or $_.Extension -eq ".cmd") -and
            $_.FullName -notmatch $excludeRegex
        }
        foreach ($it in $items) {
            if ($seen.ContainsKey($it.FullName.ToLower())) { continue }
            $seen[$it.FullName.ToLower()] = $true
            $preview = ""
            try {
                $preview = ((Get-Content -Path $it.FullName -TotalCount 3 -ErrorAction SilentlyContinue) -join " | ")
                if ($preview.Length -gt 140) { $preview = $preview.Substring(0, 140) + "..." }
            } catch {}
            $found.Add([PSCustomObject]@{
                Name    = $it.Name
                Path    = $it.FullName
                Updated = $it.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
                Preview = $preview
            })
        }
    }

    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add("=== SOVEREIGNCORE BATCH / CMD INVENTORY ($(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) ===")
    $lines.Add("Total active launchers discovered: $($found.Count)")
    $lines.Add("All core services are now consolidated under: SovereignCore_OneClick.cmd")
    $lines.Add("")
    foreach ($f in ($found | Sort-Object Name)) {
        $lines.Add("[$($f.Updated)] $($f.Name)")
        $lines.Add("   Path: $($f.Path)")
        if ($f.Preview) { $lines.Add("   Cmd : $($f.Preview)") }
    }
    Write-Utf8NoBom -Path $BatchReport -Text ($lines -join "`r`n")
    return $found.Count
}

if ($ScanBatchesOnly) {
    $c = Invoke-BatchInventory
    Write-Host "[OK] Inventoried $c batch/cmd files -> $BatchReport" -ForegroundColor Green
    exit 0
}

# ==============================================================================
# 3. HARDWARE GOVERNOR (7.82 GB RAM PROTECTION)
# ==============================================================================
function Get-FreeRamMB {
    try {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        return [math]::Round($os.FreePhysicalMemory / 1024, 0)
    } catch {
        return 2048
    }
}

function Test-LocalPort {
    param([int]$Port)
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $ar = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne(500, $false)
        if ($ok -and $tcp.Connected) { $tcp.Close(); return $true }
        $tcp.Close()
        return $false
    } catch {
        return $false
    }
}

function Test-ProcessByCmdLine {
    param([string]$Needle)
    try {
        $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.CommandLine -and $_.CommandLine -like "*$Needle*"
        }
        return ($null -ne $procs -and @($procs).Count -gt 0)
    } catch {
        return $false
    }
}

# ==============================================================================
# 4. AUTONOMOUS SELF-HEALING SERVICE ENGINE (WITH CRASH-LOOP PROTECTION)
# ==============================================================================
$RestartHistory = @{}

function Can-Restart {
    param([string]$ServiceKey)
    $now = Get-Date
    if (-not $RestartHistory.ContainsKey($ServiceKey)) {
        $RestartHistory[$ServiceKey] = New-Object System.Collections.Generic.List[datetime]
    }
    # Keep only restarts within the last 10 minutes
    $recent = $RestartHistory[$ServiceKey] | Where-Object { ($now - $_).TotalMinutes -lt 10 }
    $RestartHistory[$ServiceKey] = New-Object System.Collections.Generic.List[datetime]
    foreach ($t in $recent) { $RestartHistory[$ServiceKey].Add($t) }

    if ($RestartHistory[$ServiceKey].Count -ge 3) {
        return $false
    }
    $RestartHistory[$ServiceKey].Add($now)
    return $true
}

function Find-FirstPath {
    param([string[]]$Candidates)
    foreach ($p in $Candidates) {
        if (Test-Path $p) { return $p }
    }
    return $null
}

$FlaskPath     = Find-FirstPath @("$CoreRoot\flask_server.py", "$LocalAIRoot\flask_server.py", "C:\Users\toome\OneDrive\Desktop\SovereignCore\flask_server.py")
$WatchdogPy    = Find-FirstPath @("$CoreRoot\watchdog.py", "$LocalAIRoot\watchdog.py")
$JobWatchPs1   = Find-FirstPath @("$CoreRoot\JobHunter\Watchdog-JobHunter.ps1")
$GitDaemonPs1  = Find-FirstPath @("$GitRoot\automation\02_SovereignGit_SelfHeal_Daemon_v3.ps1")

function Invoke-SelfHealPass {
    $freeRam = Get-FreeRamMB
    $status = [ordered]@{
        timestamp_est = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        free_ram_mb   = $freeRam
        ollama        = "OFFLINE"
        flask_hud     = "NOT_FOUND"
        jobhunter_wd  = "NOT_FOUND"
        core_watchdog = "NOT_FOUND"
        github_task   = "NOT_REGISTERED"
    }

    # --- 1. Ollama Local LLM Server (Port 11434) ---
    if (Test-LocalPort -Port 11434) {
        $status.ollama = "ONLINE"
    } elseif ($freeRam -gt 1200) {
        $ollamaExe = Get-Command ollama -ErrorAction SilentlyContinue
        if ($ollamaExe -and (Can-Restart "ollama")) {
            Start-Process -FilePath $ollamaExe.Source -ArgumentList "serve" -WindowStyle Hidden
            Start-Sleep -Seconds 2
            $status.ollama = if (Test-LocalPort -Port 11434) { "HEALED" } else { "STARTING" }
            Log-Ctrl "Self-healed Ollama local LLM server (port 11434)." "OK"
        }
    } else {
        $status.ollama = "RAM_GUARD_SKIP"
    }

    # --- 2. SovereignCore Flask-SocketIO HUD Server (Port 5000) ---
    if ($FlaskPath) {
        if (Test-LocalPort -Port 5000) {
            $status.flask_hud = "ONLINE"
        } elseif ($freeRam -gt 900 -and (Can-Restart "flask_hud")) {
            Start-Process -FilePath "python.exe" -ArgumentList "`"$FlaskPath`"" -WorkingDirectory (Split-Path -Parent $FlaskPath) -WindowStyle Hidden
            Start-Sleep -Seconds 2
            $status.flask_hud = if (Test-LocalPort -Port 5000) { "HEALED" } else { "STARTING" }
            Log-Ctrl "Self-healed Flask HUD server ($FlaskPath)." "OK"
        } else {
            $status.flask_hud = "THROTTLED"
        }
    }

    # --- 3. JobHunter 24/7 Inbox Watchdog ---
    if ($JobWatchPs1) {
        if (Test-ProcessByCmdLine -Needle "Watchdog-JobHunter.ps1") {
            $status.jobhunter_wd = "ONLINE"
        } elseif ($freeRam -gt 800 -and (Can-Restart "jobhunter_wd")) {
            Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$JobWatchPs1`"" -WindowStyle Hidden
            $status.jobhunter_wd = "HEALED"
            Log-Ctrl "Self-healed JobHunter 24/7 Watchdog." "OK"
        } else {
            $status.jobhunter_wd = "THROTTLED"
        }
    }

    # --- 4. SovereignCore Python Watchdog ---
    if ($WatchdogPy) {
        if (Test-ProcessByCmdLine -Needle "watchdog.py") {
            $status.core_watchdog = "ONLINE"
        } elseif ($freeRam -gt 800 -and (Can-Restart "core_watchdog")) {
            Start-Process -FilePath "python.exe" -ArgumentList "`"$WatchdogPy`"" -WorkingDirectory (Split-Path -Parent $WatchdogPy) -WindowStyle Hidden
            $status.core_watchdog = "HEALED"
            Log-Ctrl "Self-healed SovereignCore watchdog.py." "OK"
        } else {
            $status.core_watchdog = "THROTTLED"
        }
    }

    # --- 5. GitHub Portfolio Scheduled Task ---
    $ghTask = Get-ScheduledTask -TaskName "SovereignCore_GitHub_SelfHeal" -ErrorAction SilentlyContinue
    if ($ghTask) {
        $status.github_task = $ghTask.State.ToString().ToUpper()
    }

    # Persist unified telemetry into sovereign_state.json
    try {
        $st = if (Test-Path $StateJson) { Get-Content $StateJson -Raw | ConvertFrom-Json } else { [PSCustomObject]@{} }
        $st | Add-Member -MemberType NoteProperty -Name "unified_control" -Value ([PSCustomObject]$status) -Force
        Write-Utf8NoBom -Path $StateJson -Text ($st | ConvertTo-Json -Depth 6)
    } catch {}

    return $status
}

# ==============================================================================
# 5. MAIN AUTONOMOUS LOOP + HIGH-CONTRAST HUD
# ==============================================================================
$batchCount = Invoke-BatchInventory
Log-Ctrl "SovereignCore Unified Control initialized. Inventoried $batchCount batch/cmd launchers." "OK"

if ($Headless) {
    while ($true) {
        $null = Invoke-SelfHealPass
        Start-Sleep -Seconds 60
    }
} else {
    while ($true) {
        $st = Invoke-SelfHealPass
        Clear-Host
        Write-Host "==========================================================================" -ForegroundColor Cyan
        Write-Host "  SOVEREIGNCORE :: UNIFIED AUTONOMOUS COMMAND & SELF-HEAL HUD (ORACLE)" -ForegroundColor Cyan
        Write-Host "==========================================================================" -ForegroundColor Cyan
        Write-Host "  Time: $($st.timestamp_est) EST  |  Free RAM: $($st.free_ram_mb) MB  |  Batch Files Mapped: $batchCount" -ForegroundColor Gray
        Write-Host "--------------------------------------------------------------------------" -ForegroundColor DarkGray

        $rows = @(
            @("Ollama Local LLM (11434)",      $st.ollama),
            @("Flask-SocketIO HUD (5000)",     $st.flask_hud),
            @("JobHunter 24/7 Watchdog",       $st.jobhunter_wd),
            @("SovereignCore watchdog.py",     $st.core_watchdog),
            @("GitHub Self-Heal Task (4h)",    $st.github_task)
        )
        foreach ($r in $rows) {
            $color = switch -Wildcard ($r[1]) {
                "ONLINE*"   { "Green" }
                "READY*"    { "Green" }
                "RUNNING*"  { "Green" }
                "HEALED*"   { "Yellow" }
                "STARTING*" { "Yellow" }
                "NOT_*"     { "DarkGray" }
                default     { "Red" }
            }
            Write-Host ("  {0,-30} : {1}" -f $r[0], $r[1]) -ForegroundColor $color
        }

        Write-Host "--------------------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host "  [R] Force Heal Now   [J] Open JobHunter HUD   [G] Sync GitHub Portfolio" -ForegroundColor White
        Write-Host "  [B] Open Batch Map   [L] Open Master Log      [Q] Exit HUD" -ForegroundColor White
        Write-Host "==========================================================================" -ForegroundColor Cyan
        Write-Host "  Auto-healing every 60s... Press a key or leave running in background." -ForegroundColor DarkCyan

        $deadline = (Get-Date).AddSeconds(60)
        while ((Get-Date) -lt $deadline) {
            if ([Console]::KeyAvailable) {
                $key = [Console]::ReadKey($true).KeyChar.ToString().ToUpper()
                switch ($key) {
                    "R" { break }
                    "J" {
                        $jh = "$CoreRoot\JobHunter\bin\jobhunter_core.py"
                        if (Test-Path $jh) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$jh' hud`"" }
                    }
                    "G" {
                        if ($GitDaemonPs1) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$GitDaemonPs1`" -RunOnce" }
                    }
                    "B" {
                        if (Test-Path $BatchReport) { Start-Process notepad.exe -ArgumentList "`"$BatchReport`"" }
                    }
                    "L" {
                        if (Test-Path $MasterLog) { Start-Process notepad.exe -ArgumentList "`"$MasterLog`"" }
                    }
                    "Q" {
                        $Mutex.ReleaseMutex()
                        exit 0
                    }
                }
                if ($key -eq "R") { break }
            }
            Start-Sleep -Milliseconds 250
        }
    }
}
