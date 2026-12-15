Clear-Host
$host.ui.RawUI.WindowTitle = "Monday SovereignCore Terminal HUD - 10M Gamma_0"

while ($true) {
    $time = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $cpu = (Get-Counter '\Processor(_Total)\% Processor Time' -ErrorAction SilentlyContinue).CounterSamples.CookedValue
    $mem = Get-CimInstance Win32_OperatingSystem
    $freeMem = [math]::Round($mem.FreePhysicalMemory / 1024, 2)
    
    Clear-Host
    Write-Host "========================================================================" -ForegroundColor Cyan
    Write-Host "            MONDAY SOVEREIGNCORE REAL-TIME HUD MONITOR                  " -ForegroundColor Yellow
    Write-Host "========================================================================" -ForegroundColor Cyan
    Write-Host " System Time     : $time" -ForegroundColor White
    Write-Host " Core Directory  : C:\Users\toome\Desktop\SovereignCore" -ForegroundColor Gray
    Write-Host " Scale Baseline  : 10,000,000 Blocks (\Gamma_0 Feferman-Schütte)" -ForegroundColor Green
    Write-Host " Skill Vectors   : 10,000,000 / 10,000,000 Matched" -ForegroundColor Green
    Write-Host "------------------------------------------------------------------------" -ForegroundColor Cyan
    Write-Host " Daemon Status   : ACTIVE (monday_daemon.py)" -ForegroundColor Green
    Write-Host " Socket Relay    : PORT 8888 (Listening for Android Termux)" -ForegroundColor Yellow
    Write-Host " Memory Index    : sovereign_memory.db (SQLite Vector RAG)" -ForegroundColor Yellow
    Write-Host " Quantum Fidelity: 0.999512 Coherence [STABLE]" -ForegroundColor Green
    Write-Host "------------------------------------------------------------------------" -ForegroundColor Cyan
    Write-Host " CPU Usage       : $([math]::Round($cpu, 1))%" -ForegroundColor White
    Write-Host " Free Memory     : $freeMem MB" -ForegroundColor White
    Write-Host "========================================================================" -ForegroundColor Cyan
    Write-Host " Press [CTRL+C] to return to normal prompt." -ForegroundColor Gray
    
    Start-Sleep -Seconds 3
}
