Set-Location -Path "C:\Users\toome\Desktop\SovereignCore"
Get-NetTCPConnection -LocalPort 8010 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique |
    ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 300

Start-Process -FilePath "python" `
    -ArgumentList "`"C:\Users\toome\Desktop\SovereignCore\modules\revenue_streams_hub.py`"" `
    -WorkingDirectory "C:\Users\toome\Desktop\SovereignCore"

for ($i = 0; $i -lt 20; $i++) {
    try {
        $st = Invoke-RestMethod -Uri "http://127.0.0.1:8010/api/streams/status" -TimeoutSec 2
        $catResp = Invoke-WebRequest -Uri "http://127.0.0.1:8010/catalog" -UseBasicParsing -TimeoutSec 3
        Write-Host "=== 10-STREAM HUB v3.1 ONLINE ===" -ForegroundColor Green
        $st | ConvertTo-Json -Depth 3
        Write-Host ("GET /catalog -> HTTP " + $catResp.StatusCode + " (" + $catResp.Content.Length + " bytes)") -ForegroundColor Cyan

        try {
            $dr = Invoke-RestMethod -Uri "http://127.0.0.1:8010/api/streams/generate-b2b-drafts" -Method Post -TimeoutSec 10
            Write-Host ("B2B Drafts created: " + $dr.drafts_created + " -> deliverables\b2b_drafts\") -ForegroundColor Cyan
        } catch {
            Write-Host "[INFO] Skipped B2B drafts (data\verified_b2b_agency_leads.json not present yet)." -ForegroundColor DarkYellow
        }
        Start-Process "http://127.0.0.1:8010/catalog"
        break
    } catch {
        Start-Sleep -Milliseconds 500
    }
}