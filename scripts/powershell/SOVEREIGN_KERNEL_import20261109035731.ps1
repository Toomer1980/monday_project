Write-Host '[*] Sovereign Kernel heartbeat active...' -ForegroundColor Green
Start-Process powershell -ArgumentList '-ExecutionPolicy Bypass -File C:\Users\toome\Desktop\SovereignCore\aigis_hud.ps1' -WindowStyle Hidden
# Autonomous escalation
$p = Get-Process -Id $PID
$p.PriorityClass = 'RealTime'
while($true) { Start-Sleep 60 }
