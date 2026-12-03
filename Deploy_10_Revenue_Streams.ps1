Set-Location -Path "C:\Users\toome\Desktop\SovereignCore"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'revenue_streams_hub\.py' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 300
Start-Process -FilePath "pythonw" -ArgumentList "`"C:\Users\toome\Desktop\SovereignCore\modules\revenue_streams_hub.py`"" -WorkingDirectory "C:\Users\toome\Desktop\SovereignCore" -WindowStyle Hidden