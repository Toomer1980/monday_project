$p = "C:\Users\toome\Desktop\SovereignCore\install_p14_100pct.ps1"
$c = Get-Clipboard -Raw
if ($c -notmatch "PHASE 14 FINAL 100") { Write-Host "Copy the Phase 14 block below first." -ForegroundColor Yellow } else { [IO.File]::WriteAllText($p, $c); powershell -NoProfile -ExecutionPolicy Bypass -File$p }