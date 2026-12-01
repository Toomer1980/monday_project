$logDir = "C:\Users\toome\Desktop\SovereignCore\logs"
if (Test-Path $logDir) {
    Get-ChildItem -Path $logDir -Filter "*.log" -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Length -gt 10MB } |
        ForEach-Object { Move-Item $_.FullName ($_.FullName + ".old") -Force -ErrorAction SilentlyContinue }
}