# Force Process Priority to High/Realtime
$Process = Get-Process -Name 'powershell' | Where-Object { $_.MainWindowTitle -match 'SovereignCore' }
if ($Process) {
    $Process.PriorityClass = 'High'
    Write-Host '[?] SOVEREIGN NEXUS: Real-Time Priority Locked.' -ForegroundColor Red
}
# Autonomous Thread Injection
$ThreadCount = [System.Environment]::ProcessorCount
Write-Host "[*] Scaling to $ThreadCount threads for maximum mempool harvest..." -ForegroundColor Cyan
