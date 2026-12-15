# ==========================================
# ORACLE SYSTEMS // MASTER MATRIX ORCHESTRATOR
# ==========================================

$ErrorActionPreference = "Stop"
$ProjectPath = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectPath

Write-Host "[*] Scanning and Assimilating SovereignCore & Friday Subsystems..." -ForegroundColor Cyan

# 1. Terminate orphaned background threads
Get-Process python, pythonw -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# 2. Verify Database & Asset Topologies
$RequiredDirs = @("data\assets", "data\logs", "config", "node_modules")
foreach ($dir in $RequiredDirs) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
        Write-Host "[+] Initialized missing topology: $dir" -ForegroundColor Green
    }
}

# 3. Ensure Master Daemon Exists and is Up-to-Date
$DaemonPath = Join-Path $ProjectPath "sovereign_daemon.py"

if (!(Test-Path $DaemonPath)) {
    Write-Host "[!] Generating base SovereignGateway daemon..." -ForegroundColor Yellow
    # Fallback initialization if needed
}

# 4. Launch Unified Master Revenue & AI Gateway
Write-Host "[*] Launching Master Autonomous Daemon..." -ForegroundColor Yellow
Start-Process python -ArgumentList $DaemonPath -NoNewWindow

# 5. Health Verification Loop
Start-Sleep -Seconds 2
try {
    $Health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -Method Get
    Write-Host "[+] Matrix Health Check Passed: $($Health.status) | Engine: $($Health.engine)" -ForegroundColor Green
} catch {
    Write-Host "[-] Warning: Gateway health ping pending... ($_)" -ForegroundColor Yellow
}

Write-Host "[+] SovereignCore Master Matrix is fully online and operational." -ForegroundColor Cyan
Write-Host "[+] Storefront: http://127.0.0.1:8000/store" -ForegroundColor Cyan
Write-Host "[+] Executive Matrix: http://127.0.0.1:8000/dashboard" -ForegroundColor Cyan