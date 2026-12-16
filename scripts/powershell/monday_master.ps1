$host.UI.RawUI.WindowTitle = 'M.O.N.D.A.Y.'
Write-Host '[+] M.O.N.D.A.Y. SYSTEM ACTIVE' -ForegroundColor Magenta

# Restarting core processes...
Start-Process powershell -ArgumentList '-NoExit -Command & "C:\Users\toome\Brooklyn-R&D\Training\EMT_Licensure\Run_Training.ps1"'
Start-Process powershell -ArgumentList '-NoExit -Command & "C:\Users\toome\SovereignCore\Financial_Node.ps1"'

while ($true) { Start-Sleep -Seconds 60 }
