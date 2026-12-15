# SovereignCore Master Controller
$RootDir = "C:\Users\toome\Desktop\SovereignCore"
$Components = @{
    "HUD"           = "$RootDir\hud.py"
    "Watchdog"      = "$RootDir\watchdog.py"
    "EventListener" = "$RootDir\event_listener.py"
}

function Start-SovereignCore {
    Write-Host "--- Initializing SovereignCore Neural Link ---" -ForegroundColor Cyan
    foreach ($Name in $Components.Keys) {
        $ScriptPath = $Components[$Name]
        Write-Host "[+] Launching $Name..." -ForegroundColor Green
        # Launches in a new detached window
        Start-Process python -ArgumentList $ScriptPath -WindowStyle Normal -PassThru
    }
    Write-Host "--- System Online. HUD is active. ---" -ForegroundColor Cyan
}

function Stop-SovereignCore {
    Write-Host "[!] Shutting down all SovereignCore processes..." -ForegroundColor Yellow
    Get-Process python -ErrorAction SilentlyContinue | Where-Object { 
        $_.MainWindowTitle -ne "" # Simple filter; refine as needed 
    } | Stop-Process -Force
    Write-Host "--- System Offline. ---" -ForegroundColor Red
}

# Simple Menu
$choice = Read-Host "Select: [1] Start All [2] Stop All [3] Exit"
switch ($choice) {
    "1" { Start-SovereignCore }
    "2" { Stop-SovereignCore }
    "3" { exit }
}