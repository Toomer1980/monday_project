C:\Users\toome\Desktop\SovereignCore = "C:\Users\toome\Desktop\SovereignCore"
Set-Location C:\Users\toome\Desktop\SovereignCore

# Launch live HUD window
Start-Process powershell -ArgumentList "-NoExit -Command cd 'C:\Users\toome\Desktop\SovereignCore'; python hud.py"

# Launch Background Engines
Start-Process python -ArgumentList "sentinel.py" -WorkingDirectory C:\Users\toome\Desktop\SovereignCore -WindowStyle Hidden
Start-Process python -ArgumentList "autonomous_loop.py" -WorkingDirectory C:\Users\toome\Desktop\SovereignCore -WindowStyle Hidden
Start-Process python -ArgumentList "mempool_sync.py" -WorkingDirectory C:\Users\toome\Desktop\SovereignCore -WindowStyle Hidden
