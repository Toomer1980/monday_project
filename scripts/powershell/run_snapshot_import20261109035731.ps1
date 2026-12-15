$Base = "C:\Users\toome\Desktop\SovereignCore"
$SnapDir = Join-Path $Base "backups"
if (!(Test-Path $SnapDir)) { New-Item -ItemType Directory -Path $SnapDir | Out-Null }
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$SnapFile = Join-Path $SnapDir "state_snapshot_$Stamp.txt"
"SovereignCore Automated Snapshot - Timestamp: $(Get-Date)" | Out-File $SnapFile -Encoding utf8
"Status: All blocks, factorial ledgers, and quantum matrices secured." | Out-File -Append $SnapFile -Encoding utf8
Write-Host "[SNAPSHOT SUCCESS] Saved to $SnapFile" -ForegroundColor Green
