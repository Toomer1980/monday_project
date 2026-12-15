$Root = "C:\Users\toome\Desktop\SovereignCore"
Set-Location -Path $Root

Write-Host "=== [1/4] INSPECTING & RESTARTING PORT 8010 ===" -ForegroundColor Cyan
$pids = Get-NetTCPConnection -LocalPort 8010 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($p in $pids) {
    $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$p" -ErrorAction SilentlyContinue).CommandLine
    Write-Host "  Stopping PID $p -> $cmd" -ForegroundColor Yellow
    Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Milliseconds 800
Start-Process -FilePath "python" -ArgumentList "`"$Root\modules\local_100stream_hub.py`"" -WorkingDirectory $Root -WindowStyle Minimized

for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $st = Invoke-RestMethod "http://127.0.0.1:8010/api/streams/status" -TimeoutSec 2
        Write-Host ("  [8010 RESPONSE] version={0} | streams_count={1} | stripe={2}" -f $st.version, $st.streams_count, $st.stripe_key_mode) -ForegroundColor Green
        break
    } catch {}
}

Write-Host "`n=== [2/4] CHECKING REPLIES OVER HTTPS 443 OAUTH ===" -ForegroundColor Cyan
& python "$Root\modules\gmail_oauth_reply_watcher.py"

Write-Host "`n=== [3/4] WAKING & VERIFYING CLOUD RENDER (45s TIMEOUT) ===" -ForegroundColor Cyan
try {
    $rc = Invoke-RestMethod "https://sovereigncore-gateway.onrender.com/api/streams/status" -TimeoutSec 45
    Write-Host ("  [RENDER LIVE] version={0} | streams_count={1} | stripe={2}" -f $rc.version, $rc.streams_count, $rc.stripe_key_mode) -ForegroundColor Green
} catch {
    Write-Host ("  [RENDER WARN] Still deploying or waking: {0}" -f $_.Exception.Message) -ForegroundColor Yellow
}

Write-Host "`n=== [4/4] UPDATED EXECUTIVE COMMAND BRIEF ===" -ForegroundColor Cyan
& python "$Root\modules\executive_command_brief.py"