Write-Host "[*] Purging residual processes..." -ForegroundColor Yellow
Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue

Write-Host "[*] Initializing Core Infrastructure..." -ForegroundColor Cyan
Start-Process python -ArgumentList "C:\Users\toome\Desktop\SovereignCore\exchange_bridge.py" -WindowStyle Hidden
Start-Process python -ArgumentList "C:\Users\toome\Desktop\SovereignCore\decision_matrix.py" -WindowStyle Hidden
Start-Process python -ArgumentList "C:\Users\toome\Desktop\SovereignCore\ledger_writer.py" -WindowStyle Hidden

Write-Host "[*] Allowing 3 seconds for node synchronization..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

Write-Host "[+] Launching Talisman HUD..." -ForegroundColor Green
python C:\Users\toome\Desktop\SovereignCore\monday_talisman.py
