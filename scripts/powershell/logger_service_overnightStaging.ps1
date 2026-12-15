$LogFile = "C:\Users\toome\Desktop\SovereignCore\assimilation.py.log"
$LedgerFile = "C:\Users\toome\Desktop\SovereignCore\state_matrix.ledger"

# Clear existing ledger and process the latest 50 entries
Write-Host "[*] Compiling Cognitive Logs..." -ForegroundColor Cyan
Get-Content $LogFile -Tail 50 | Select-Object -Skip 1 | ForEach-Object {
    $entry = $_
    if ($entry -match "\[COGNITION\] Ollama Output: (.*)") {
        $data = $matches[1]
        Add-Content -Path $LedgerFile -Value "$([DateTime]::Now) | $data"
    }
}
Write-Host "[+] Matrix Updated. Ledger located at: $LedgerFile" -ForegroundColor Green
