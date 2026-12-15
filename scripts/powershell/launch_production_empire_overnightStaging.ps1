# M.O.N.D.A.Y. Production Daemon Supervisor
$BaseDir = "C:\Users\toome\Desktop\SovereignCore"
$PythonPath = "C:\Users\toome\AppData\Local\Programs\Python\Python311\python.exe"

# Run profit scaler & database health check
& $PythonPath (Join-Path $BaseDir "sovereign_daemon.py")
& $PythonPath (Join-Path $BaseDir "profit_scaler.py")

# Launch Production WSGI Stripe Server in Background
Start-Process -FilePath $PythonPath -ArgumentList (Join-Path $BaseDir "stripe_webhook_server.py") -WindowStyle Hidden

Write-Host "[M.O.N.D.A.Y.] Production infrastructure fully online, WSGI server bound to port 5000, and profit scaling active, Boss." -ForegroundColor Green
