# 1. Setup paths
$envPath = "C:\Users\toome\Desktop\SovereignCore\friday_env\Scripts\python.exe"
$ledgerPath = "C:\Users\toome\Desktop\SovereignCore\ledger.json"
$seedFile = "C:\Users\toome\Desktop\seed.txt"

# 2. Verify seed file exists
if (-not (Test-Path $seedFile)) {
    Write-Host "ERROR: Please create seed.txt on your desktop with your seed phrase first." -ForegroundColor Red
    exit
}

$seedPlain = Get-Content $seedFile -Raw
$paths = @("m/44'/0'/0'/0/0", "m/84'/0'/0'/0/0", "m/88'/0'/0'/0/0")

# 3. Scanning loop
foreach ($path in $paths) {
    Write-Host "Checking path: $path..." -ForegroundColor Cyan
    $cmd = "from bip_utils import Bip39SeedGenerator, Bip44, Bip44Coins; seed = Bip39SeedGenerator('$seedPlain').Generate(); print(Bip44.FromSeed(seed, Bip44Coins.BITCOIN).Purpose(int('$path'.split('/')[1].replace(\"'\", ''))).Coin(Bip44Coins.BITCOIN).Account(0).Change(0).AddressIndex(0).PublicKey().ToAddress())"
    
    $address = & $envPath -c $cmd
    $address = $address.Trim()
    
    # Check balance
    $api = "https://mempool.space/api/address/$address"
    $stats = (Invoke-RestMethod -Uri $api).chain_stats
    $balance = $stats.funded_txo_sum - $stats.spent_txo_sum
    
    if ($balance -gt 0) {
        Write-Host "SUCCESS: Found $balance Satoshis at $address" -ForegroundColor Green
        
        # Repair the ledger
        $json = [PSCustomObject]@{
            active_address = $address
            derivation_path = $path
            status = "RESTORED"
        } | ConvertTo-Json
        
        $json | Set-Content $ledgerPath
        Write-Host "Ledger.json repaired." -ForegroundColor Yellow
        break
    }
}

# 4. Clean up sensitive data
Remove-Item $seedFile -Force
Write-Host "Recovery complete. Temporary files purged." -ForegroundColor White