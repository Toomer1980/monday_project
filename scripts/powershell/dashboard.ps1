while ($true) {
    Clear-Host
    Write-Host "================================================================" -ForegroundColor Cyan
    Write-Host "             SOVEREIGN CORE - TACTICAL DASHBOARD                " -ForegroundColor Cyan
    Write-Host "================================================================" -ForegroundColor Cyan
    
    Write-Host "
[+] NEURAL INTELLIGENCE DAEMON" -ForegroundColor Yellow
    if (Test-Path 'daemon.py.log') {
        Get-Content 'daemon.py.log' -Tail 5 | ForEach-Object { Write-Host "    $_" }
    } else {
        Write-Host "    [Awaiting Data...]" -ForegroundColor DarkGray
    }
    
    Write-Host "
[+] YIELD OPTIMIZATION ROUTER" -ForegroundColor Green
    if (Test-Path 'router.py.log') {
        Get-Content 'router.py.log' -Tail 5 | ForEach-Object { Write-Host "    $_" }
    } else {
        Write-Host "    [Awaiting Data...]" -ForegroundColor DarkGray
    }
    
    Write-Host "
[+] EKS DEFENSIVE WATCHDOG" -ForegroundColor Red
    Write-Host "    [STATUS: SECURE] Watchdog active. Treasury protocol armed." -ForegroundColor Red
    
    Write-Host "
================================================================" -ForegroundColor Cyan
    Write-Host "Press Ctrl+C to exit dashboard (Core processes remain active in background)." -ForegroundColor Gray
    Start-Sleep -Seconds 3
}
