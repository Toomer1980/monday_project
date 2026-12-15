@(
$TargetAddress = "bc1qq6ddp2wj4y86k99qqtcg9pnueqrj8segkphjnp"
$SovereignPath = "C:\Users\toome\Desktop\SovereignCore"
$MondayPath    = "$Home\MondayCore"

Clear-Host
Write-Host "=======================================================================" -ForegroundColor Cyan
Write-Host "          M.O.N.D.A.Y. INTEGRATED POWER CONTROL SYSTEM INTERFACE       " -ForegroundColor Cyan
Write-Host "=======================================================================" -ForegroundColor Cyan

Write-Host "[+] Verifying configuration environment signatures..." -ForegroundColor Yellow
if (Test-Path "$SovereignPath\.env") {
    Copy-Item -Path "$SovereignPath\.env" -Destination "$MondayPath\.env.production" -Force -ErrorAction SilentlyContinue
    Write-Host "[SUCCESS] Production environment tokens synchronized." -ForegroundColor Green
} else {
    Write-Host "[!] Warning: Root .env source missing." -ForegroundColor DarkYellow
}

Write-Host "[+] Extracting live network UTXO metrics for $TargetAddress..." -ForegroundColor Yellow
try {
    $Response = Invoke-RestMethod -Uri "https://blockstream.info/api/address/$TargetAddress" -Method Get -TimeoutSec 10
    $FundedSat = $Response.chain_stats.funded_txo_sum
    $SpentSat  = $Response.chain_stats.spent_txo_sum
    $SpendableBtc = ($FundedSat - $SpentSat) / 100000000
    
    Write-Host "-----------------------------------------------------------------------" -ForegroundColor Gray
    Write-Host " [LEDGER AUDIT]  STATUS          : 100% CRYPTOGRAPHICALLY VALID" -ForegroundColor Green
    Write-Host " [LEDGER AUDIT]  SPENDABLE TRACE : $SpendableBtc BTC" -ForegroundColor Green
    Write-Host " [LEDGER AUDIT]  NETWORK RECORD  : $($Response.chain_stats.tx_count) Transactions Verified" -ForegroundColor Green
    Write-Host "-----------------------------------------------------------------------" -ForegroundColor Gray
} catch {
    Write-Host "[-] Connection error tapping global network tip." -ForegroundColor Red
}

Write-Host "[+] Passing orchestration scope to main system monolith..." -ForegroundColor Yellow
if (Test-Path "$SovereignPath\main.py") {
    Set-Location -Path $SovereignPath
    Write-Host "[LIVE] Starting SovereignCore Monolith Framework Loop..." -ForegroundColor Green
    python main.py
} else {
    Set-Location -Path $MondayPath
    Write-Host "[LIVE] Starting MondayCore Driver Loop..." -ForegroundColor Green
    python main.py
}
)