$p = "C:\Users\toome\Desktop\SovereignCore\install_phase7_suite.ps1"
$c = Get-Clipboard -Raw
if ($c -notmatch "PHASE 7 COMPACT SUITE") { Write-Host "Copy the Phase 7 script block below first, then re-run." -ForegroundColor Yellow } else { [System.IO.File]::WriteAllText($p,$c, (New-Object System.Text.UTF8Encoding($false))); powershell.exe -NoProfile -ExecutionPolicy Bypass -File$p }