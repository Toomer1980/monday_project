$Root = "C:\Users\toome\Desktop\SovereignCore"
Set-Location -Path $Root

Write-Host "=== [1/4] RESTARTING LOCAL 100-STREAM HUB (PORT 8010) ===" -ForegroundColor Cyan
Get-NetTCPConnection -LocalPort 8010 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique |
    ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }

Start-Sleep -Milliseconds 600
Start-Process -FilePath "python" -ArgumentList "`"$Root\modules\local_100stream_hub.py`"" -WorkingDirectory $Root -WindowStyle Minimized

$HubOnline = $false
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $st = Invoke-RestMethod "http://127.0.0.1:8010/api/streams/status" -TimeoutSec 2
        if ($st.streams_count -ge 100) {
            Write-Host ("[OK] Port 8010 LIVE -> v{0} | Streams={1} | Stripe={2}" -f $st.version, $st.streams_count, $st.stripe_key_mode) -ForegroundColor Green
            $HubOnline = $true
            break
        }
    } catch {}
}
if (-not $HubOnline) {
    Write-Host "[ERR] Port 8010 did not answer within 20s. Run local_100stream_hub.py directly to see its traceback." -ForegroundColor Red
}

Write-Host "`n=== [2/4] VERIFYING GMAIL HTTPS 443 OAUTH ===" -ForegroundColor Cyan
& python "$Root\modules\autonomous_outreach_dispatcher.py" --test-auth

Write-Host "`n=== [3/4] FIRING LIVE BATCH #1 (5 PROSPECTS) & CHECKING REPLIES ===" -ForegroundColor Cyan
if ($LASTEXITCODE -eq 0) {
    & python "$Root\modules\autonomous_outreach_dispatcher.py" --send --limit 5
    & python "$Root\modules\autonomous_outreach_dispatcher.py" --check-replies
} else {
    Write-Host "[WARN] Gmail OAuth check failed; skipped live dispatch." -ForegroundColor Yellow
}

Write-Host "`n=== [4/4] EXECUTIVE COMMAND BRIEF ===" -ForegroundColor Cyan
& python "$Root\modules\executive_command_brief.py"