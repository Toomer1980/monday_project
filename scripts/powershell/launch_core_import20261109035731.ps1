$WorkingDir = 'C:\Users\toome\Desktop\SovereignCore'
Set-Location $WorkingDir

Write-Host '[M.O.N.D.A.Y.] Cleaning stale network processes...' -ForegroundColor Yellow
Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1

$Modules = @('prophet_pipeline.py', 'swarm_api.py', 'divination_core.py', 'monday_hud.py')

foreach ($File in $Modules) {
    Write-Host "[M.O.N.D.A.Y.] Initializing $File..." -ForegroundColor Cyan
    Start-Process cmd -ArgumentList "/k", "python", "$File" -WorkingDirectory $WorkingDir
    Start-Sleep -Seconds 1
}
