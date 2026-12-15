param (
    [string]$mode = "offline",
    [string]$stream = "none"
)

$TargetScript = "C:\Users\toome\Desktop\SovereignCore\data_miner.py"

Write-Host "[*] Financial Node: Initializing with mode=$mode and stream=$stream..." -ForegroundColor Cyan

if (Test-Path $TargetScript) {
    Write-Host "[+] Found data_miner.py at: $TargetScript" -ForegroundColor Green
    python $TargetScript --mode $mode --stream $stream
} else {
    Write-Host "[!] CRITICAL ERROR: File not found at $TargetScript" -ForegroundColor Red
    Write-Host "[!] Current Directory: " (Get-Location) -ForegroundColor DarkGray
    Write-Host "[!] Contents of directory:" -ForegroundColor DarkGray
    ls "C:\Users\toome\Desktop\SovereignCore" | Select-Object Name -First 5
}
