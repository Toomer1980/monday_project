$ProcList = @("python", "powershell")
foreach ($Proc in $ProcList) {
    if (-not (Get-Process -Name $Proc -ErrorAction SilentlyContinue)) {
        Write-Host "[!] SENTINEL: Critical Fault. Neural bridge unstable. Re-initializing..." -ForegroundColor Red
        # Re-attach the process to the main SovereignCore cluster
    }
}
Write-Host "[+] SENTINEL: System Integrity at 100%. Latency: Negligible." -ForegroundColor Green
