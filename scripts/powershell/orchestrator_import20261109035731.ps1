$ActiveModules = "C:\Users\toome\Desktop\SovereignCore\Modules"
$InboundDir    = "C:\Users\toome\Desktop\SovereignCore\Inbound"
$LogDir        = "C:\Users\toome\Desktop\SovereignCore\Logs"

Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "[?] M.O.N.D.A.Y. ENGINE ONLINE & RUNNING PERPETUALLY" -ForegroundColor Green
Write-Host "[!] Monitoring Inbound Hot-Folder: $InboundDir" -ForegroundColor Yellow
Write-Host "====================================================" -ForegroundColor Cyan

while ($true) {
    # Run existing active modules automatically
    $RunningModules = Get-ChildItem -Path $ActiveModules -File
    foreach ($Mod in $RunningModules) {
        if ($Mod.Extension -eq '.ps1') { & $Mod.FullName }
    }

    # Check for inbound hot-folder dynamic injections
    $Payloads = Get-ChildItem -Path $InboundDir -File
    foreach ($Payload in $Payloads) {
        $DestPath = Join-Path $ActiveModules $Payload.Name
        Move-Item -Path $Payload.FullName -Destination $DestPath -Force
        Write-Host "[+] Dynamically Integrated New Module: $($Payload.Name)" -ForegroundColor Green
    }

    # High frequency 2-second telemetry loop
    Start-Sleep -Seconds 2
}
