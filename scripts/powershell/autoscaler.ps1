$LogFile = "C:\Users\toome\Desktop\SovereignCore\assimilation.py.log"
$ErrorCount = (Get-Content $LogFile | Select-String "Tor Routing Error" | Measure-Object).Count

if ($ErrorCount -gt 5) {
    Write-Host "[!] ALERT: High error rate detected ($ErrorCount). Engaging Auto-Scaler..." -ForegroundColor Yellow
    # Dynamically increase sleep duration in the miner by 5 seconds
    (Get-Content ".\data_miner.py") -replace 'time.sleep\(\d+\)', 'time.sleep(15)' | Set-Content ".\data_miner.py"
} else {
    Write-Host "[+] Status: Optimal. Error Rate: $ErrorCount" -ForegroundColor Green
}
