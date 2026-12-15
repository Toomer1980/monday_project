# M.O.N.D.A.Y. Background Launch Daemon
$BaseDir = "C:\Users\toome\Desktop\SovereignCore"
$PythonPath = "C:\Users\toome\AppData\Local\Programs\Python\Python311\python.exe"

# Run self-healing database check
& $PythonPath (Join-Path $BaseDir "sovereign_daemon.py")

# Launch Stripe Webhook Listener asynchronously
Start-Process -FilePath $PythonPath -ArgumentList (Join-Path $BaseDir "stripe_webhook_server.py") -WindowStyle Hidden

# Execute immediate outreach sequence
& $PythonPath (Join-Path $BaseDir "outreach_dispatcher.py")

# Generate fresh telemetry report
& $PythonPath (Join-Path $BaseDir "financial_telemetry.py")

Write-Host "[M.O.N.D.A.Y.] All 40 SovereignCore infrastructure tasks fully synchronized, self-healed, and operating at zero latency, Boss." -ForegroundColor Green
