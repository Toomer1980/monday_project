$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$EnvPath = Join-Path $Root ".env"
if (-not (Test-Path $EnvPath)) { New-Item -ItemType File -Path $EnvPath | Out-Null }
$lines = [System.Collections.Generic.List[string]]::new()
foreach ($ln in (Get-Content $EnvPath -ErrorAction SilentlyContinue)) { $lines.Add($ln) }

function Set-EnvKey([string]$Key, [string]$PromptText) {
    $sec = Read-Host -Prompt "$PromptText (Enter to skip/keep)" -AsSecureString
    $ptr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    $val = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($ptr).Trim()
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    if (-not $val) { return }
    $found = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match "^\s*$([regex]::Escape($Key))\s*=") {
            $lines[$i] = "$Key=$val"
            $found = $true
        }
    }
    if (-not $found) { $lines.Add("$Key=$val") }
    Write-Host "  [SAVED] $Key stored in local .env" -ForegroundColor Green
}

Write-Host "=== OPENING TOKEN PORTALS IN YOUR BROWSER ===" -ForegroundColor Yellow
Start-Process "https://printify.com/app/account/api"
Start-Process "https://developer.x.com/en/portal/dashboard"
Start-Process "https://developers.facebook.com/apps/"

Write-Host "`n=== SECURE API VAULT (.env — NEVER COMMITTED TO GIT) ===" -ForegroundColor Cyan
Set-EnvKey "PRINTIFY_API_TOKEN" "1) Printify Personal Access Token"
Set-EnvKey "PRINTIFY_SHOP_ID"   "2) Printify Shop ID (numeric)"
Set-EnvKey "X_API_KEY"          "3) X (Twitter) API Consumer Key"
Set-EnvKey "X_API_SECRET"       "4) X (Twitter) API Consumer Secret"
Set-EnvKey "X_ACCESS_TOKEN"     "5) X (Twitter) Access Token"
Set-EnvKey "X_ACCESS_SECRET"    "6) X (Twitter) Access Token Secret"
Set-EnvKey "IG_USER_ID"         "7) Instagram Business User ID"
Set-EnvKey "IG_ACCESS_TOKEN"    "8) Instagram Graph Access Token"

$utf8 = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllLines($EnvPath, $lines, $utf8)

Write-Host "`n=== LIVE API CONNECTION VERIFICATION ===" -ForegroundColor Yellow
python -c "import os, requests; env=dict(ln.strip().split('=',1) for ln in open('.env', encoding='utf-8-sig') if '=' in ln and not ln.strip().startswith('#')); pt=env.get('PRINTIFY_API_TOKEN','').strip().strip('\"'); print('  [PRINTIFY]', requests.get('https://api.printify.com/v1/shops.json', headers={'Authorization':'Bearer '+pt}, timeout=15).status_code if pt else 'Not configured yet')"
python (Join-Path $Root "modules\printify_auto_fulfiller.py")
python (Join-Path $Root "modules\short_syndicator_x_reels.py") --publish