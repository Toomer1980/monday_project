# Ensure admin privileges are active for directory locking
if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell -ArgumentList "-NoExit -File `"$PSCommandPath`"" -Verb RunAs
    Exit
}

Write-Host "[*] Launching Sovereign Infrastructure Stack..." -ForegroundColor Cyan

# 1. Spin up Bitcoin Core Daemon in a minimized background terminal window
Write-Host "[+] Initializing Bitcoin Daemon Engine..." -ForegroundColor Green
Start-Process powershell -WindowStyle Minimized -ArgumentList "-NoExit", "-Command", "cd 'C:\Program Files\Bitcoin\daemon'; .\bitcoind.exe -conf='C:\Users\toome\AppData\Roaming\Bitcoin\bitcoin.conf'"

# 2. Wait 5 seconds to ensure RPC socket binds cleanly before M.O.N.D.A.Y. checks it
Start-Sleep -Seconds 5

# 3. Spin up your Main Orchestration Loop right inside the current active console
Write-Host "[+] Attaching M.O.N.D.A.Y. Core Orchestration..." -ForegroundColor Green
python "C:\Users\toome\Desktop\SovereignCore\monday_sovereign.py"