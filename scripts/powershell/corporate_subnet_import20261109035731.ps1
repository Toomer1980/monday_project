$CoreDir    = "C:\Users\toome\Desktop\SovereignCore"
$AssetsDir  = "C:\Users\toome\Desktop\SovereignCore\Strategic_Assets"
$IslandsDir = "C:\Users\toome\Desktop\SovereignCore\Strategic_Assets\Archipelago_Tracking"

# 1. Establish the Physical Asset Tracking Matrix
foreach ($dir in @($AssetsDir, $IslandsDir)) {
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
}

# 2. Compile the Unified Oracle Bootstrapper
$BootstrapperPath = "$CoreDir\START_ORACLE_SYSTEMS.ps1"

$BootstrapperCode = @"
Write-Host '=========================================================' -ForegroundColor Cyan
Write-Host '[ ORACLE SYSTEMS LLC - SOVEREIGN CORE INITIALIZATION ]' -ForegroundColor Cyan
Write-Host '=========================================================' -ForegroundColor Cyan

`$CorePath = 'C:\Users\toome\Desktop\SovereignCore'

Write-Host '[*] Waking the Orchestrator...' -ForegroundColor DarkGray
Start-Process powershell -ArgumentList `"-ExecutionPolicy Bypass -File `"`$CorePath\Inbound\orchestrator.ps1`"`" -WindowStyle Minimized

Write-Host '[*] Deploying Sentinel Subsystem...' -ForegroundColor DarkGray
Start-Process powershell -ArgumentList `"-ExecutionPolicy Bypass -File `"`$CorePath\Inbound\sentinel_routine.ps1`"`" -WindowStyle Hidden

Write-Host '[*] Engaging Cryptographic Bridge...' -ForegroundColor DarkGray
Start-Process powershell -ArgumentList `"-ExecutionPolicy Bypass -File `"`$CorePath\Inbound\crypto_bridge.ps1`"`" -WindowStyle Hidden

Write-Host '[*] Activating Prophet Engine...' -ForegroundColor Yellow
Start-Process powershell -ArgumentList `"-ExecutionPolicy Bypass -File `"`$CorePath\Inbound\prophet_engine.ps1`"`" -WindowStyle Hidden

Write-Host '[*] Projecting A.I.G.I.S. Talisman HUD...' -ForegroundColor Cyan
Start-Process powershell -ArgumentList `"-WindowStyle Hidden -ExecutionPolicy Bypass -File `"`$CorePath\aigis_overlay.ps1`"`"

Write-Host '[+] ALL SYSTEMS GREEN. AETHERIC ENGINE ONLINE.' -ForegroundColor Green
Start-Sleep -Seconds 3
"@

Set-Content -Path $BootstrapperPath -Value $BootstrapperCode

Write-Host "[??] [COMPILER] Corporate Subnet established. Master Bootstrapper generated at root." -ForegroundColor Green
Write-Host "[??] [ASSETS] Archipelago tracking directories initialized." -ForegroundColor Blue
