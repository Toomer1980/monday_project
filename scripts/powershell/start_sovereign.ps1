function Start-SovereignCoreSystem {
    [CmdletBinding()]
    param(
        [string]$Workspace = "C:\Users\toome\Desktop\SovereignCore"
    )

    Clear-Host
    Write-Host "====================================================" -ForegroundColor Cyan
    Write-Host "     SOVEREIGNCORE DAEMON BOOTSTRAP INITIALIZATION " -ForegroundColor Cyan
    Write-Host "====================================================" -ForegroundColor Cyan
    
    if (!(Test-Path $Workspace)) {
        Write-Error "Critical Fault: Workspace matrix path missing."
        return
    }

    # Step 1: Pre-flight state database initialization check
    $DbPath = Join-Path $Workspace "state_matrix.db"
    if (!(Test-Path $DbPath)) {
        Write-Host " [*] Missing state matrix container. Initializing blank cluster..." -ForegroundColor Yellow
        New-Item -ItemType File -Path $DbPath -Force | Out-Null
    }

    # Step 2: Define active sub-modules for engine cluster orchestration
    $Modules = @{
        "Watchdog Core Orchestrator" = "orchestrator.ps1"
        "Heads-Up Visual HUD Matrix" = "hud_client.ps1"
    }

    # Step 3: Launch dependent components into independent process spaces
    foreach ($Name in $Modules.Keys) {
        $File = Join-Path $Workspace $Modules[$Name]
        if (Test-Path $File) {
            Write-Host " [+] Launching $Name..." -ForegroundColor Green
            
            # Start processes inside separate, persistent viewports passing runtime parameters
            Start-Process powershell.exe -ArgumentList "-NoExit", "-ExecutionPolicy Bypass", "-Command `". '$File';`"" -WindowStyle Normal
            Start-Sleep -Milliseconds 500
        } else {
            Write-Warning "Required submodule absent: $File"
        }
    }

    Write-Host "`n[+] Master Bootstrap sequence finalized successfully." -ForegroundColor Cyan
    Write-Host " All running processes decoupled. Core daemon returning to idle tracking mode.`n" -ForegroundColor Gray
}

Set-Alias -Name score -Value Start-SovereignCoreSystem
