param(
    [int]$MasterLimit = 3
)

$ErrorActionPreference = "Continue"
$Root = "C:\Users\toome\OneDrive\Desktop\SovereignCore"
Set-Location $Root
if (-not (Test-Path "logs")) { New-Item -ItemType Directory -Path "logs" | Out-Null }
Start-Transcript -Path (Join-Path $Root "logs\sovereign_juggernaut.log") -Append | Out-Null

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host " ORACLE SYSTEMS // MULTI-STRIPE REVENUE JUGGERNAUT ORCHESTRATOR" -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Cyan

Write-Host "`n[STRIPE 1/5] CINEMA MASTERING (4K VERTICAL/UHD + BT709 + -14 LUFS AUDIO)" -ForegroundColor Yellow
python "$Root\modules\cinema_mastering_pipeline.py" --limit $MasterLimit

Write-Host "`n[STRIPE 2/5] LUXURY VALUE LADDER & 8/8 RENDER PREVIEW GUARD" -ForegroundColor Yellow
python "$Root\modules\luxury_tier_monetizer.py"

Write-Host "`n[STRIPE 3/5] COGNITIVE AI AUTOPILOT v3 (OLLAMA + UCB1 BANDIT + CATALOG HEALER)" -ForegroundColor Yellow
python "$Root\modules\sovereign_cognitive_agent.py"

Write-Host "`n[STRIPE 4/5] PRINTIFY / SHOPIFY SYNC & LIVE ORDERS MONITOR" -ForegroundColor Yellow
python "$Root\modules\clone_codex_to_connected_printify_shop.py"
& "$Root\monday.ps1" orders

Write-Host "`n[STRIPE 5/5] 10/10 PRE-FLIGHT VERIFICATION & OFF-ONEDRIVE BACKUP" -ForegroundColor Yellow
python "$Root\modules\final_60day_preflight_signoff.py"
python "$Root\modules\backup_off_onedrive.py"

Stop-Transcript | Out-Null
Write-Host "`n[JUGGERNAUT CYCLE COMPLETE]" -ForegroundColor Green
