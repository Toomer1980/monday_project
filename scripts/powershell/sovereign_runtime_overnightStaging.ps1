$ScriptRoot = $PSScriptRoot

while ($true) {
    # The Tri-Core Execution Stack
    # 1. Friday (Sentinel) - Watchdog
    # 2. Ollama/Miner - Cognitive Ingestion
    # 3. Decision Matrix - Quantum Logic
    
    Start-Job -ScriptBlock { & (Join-Path $Using:ScriptRoot "friday_sentinel.ps1") }
    Start-Job -ScriptBlock { python (Join-Path $Using:ScriptRoot "decision_matrix.py") }
    
    # Neural Heartbeat
    Write-Host "[*] QUANTUM SYSTEM ACTIVE. Neural Sync: Synchronized." -ForegroundColor Cyan
    
    Start-Sleep -Seconds 30
}
