[CmdletBinding()]
param(
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [string]$ShopDomain = "d71auv-1c.myshopify.com",
    [string]$AccessToken = $env:SHOPIFY_ADMIN_TOKEN,
    [string]$ApiVersion = "2025-10",
    [int]$MaxRetries = 3,
    [switch]$GenerateUniquePreviews,
    [switch]$VerifyCdn,
    [switch]$UploadLocalAssets,
    [switch]$ApplyShopifyMedia,
    [switch]$PublishActive,
    [switch]$ForceMediaSync,
    [switch]$AllowUnverifiedUrls,
    [switch]$LaunchPreview
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

foreach ($sub in @("","assets","previews","json","csv","docs","designs","logs","pipeline","renders")) {
    $p = if ($sub) { Join-Path $OutputDir $sub } else { $OutputDir }
    if (-not (Test-Path -LiteralPath $p)) { New-Item -ItemType Directory -Path $p -Force | Out-Null }
}

$Utf8Bom = New-Object System.Text.UTF8Encoding($true)
$LogPath = Join-Path $OutputDir ("logs\master_v4_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))

function Write-OracleLog {
    param([string]$Message, [ValidateSet("INFO","SUCCESS","WARN","ERROR")][string]$Level = "INFO")
    $line = "[{0}] [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Message
    Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
    switch ($Level) {
        "SUCCESS" { Write-Host $line -ForegroundColor Green }
        "WARN"    { Write-Host $line -ForegroundColor Yellow }
        "ERROR"   { Write-Host $line -ForegroundColor Red }
        default   { Write-Host $line -ForegroundColor Cyan }
    }
}

function Invoke-WithRetry {
    param([scriptblock]$Action, [string]$Label, [int]$Retries = 3)
    $attempt = 0
    while ($true) {
        $attempt++
        try { return & $Action }
        catch {
            if ($attempt -ge $Retries) { throw "$Label failed after $attempt attempt(s): $($_.Exception.Message)" }
            Start-Sleep -Seconds ([Math]::Pow(2, $attempt))
        }
    }
}

function Get-OracleFileSha256 {
    param([string]$FilePath)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $fs = [System.IO.File]::OpenRead($FilePath)
        try { return ([System.BitConverter]::ToString($sha.ComputeHash($fs)) -replace '-', '').ToLowerInvariant() }
        finally { $fs.Dispose() }
    } finally { $sha.Dispose() }
}

function Get-OracleStringSha256 {
    param([string]$Text)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return ([System.BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Text))) -replace '-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

$CdnKnown = @{
    "CDX-001" = "https://cdn.shopify.com/s/files/1/1017/3422/0146/files/12175861206101922738_2048_gpu.jpg?v=1797032020"
    "CDX-002" = "https://cdn.shopify.com/s/files/1/1017/3422/0146/files/13553953267620682008_2048_gpu.jpg?v=1797032030"
    "CDX-003" = "https://cdn.shopify.com/s/files/1/1017/3422/0146/files/17649578927469108175_2048_gpu.jpg?v=1797032035"
    "CDX-004" = "https://cdn.shopify.com/s/files/1/1017/3422/0146/files/12715104120820018607_2048_gpu.jpg?v=1797032040"
    "CDX-005" = "https://cdn.shopify.com/s/files/1/1017/3422/0146/files/12152500565360382262_2048_gpu.jpg?v=1797032046"
    "CDX-006" = "https://cdn.shopify.com/s/files/1/1017/3422/0146/files/4672744567091914779_2048_gpu.jpg?v=1797032050"
}

$CatalogDefs = @(
    @{ SKU="CDX-001"; Title="CDX-001 | Codex Drop [S.T.F.U.A.M.Y.O.F.B.]"; Category="Fibonacci Codex Drops"; Type="Physical - Vintage Black Tee"; Price=28.00; Compare=38.00; Cost=13.50; Badge="CAP 144"; MediaType="IMAGE"; Accent="#f5c76b" }
    @{ SKU="CDX-002"; Title="CDX-002 | Codex Drop [W.I.T.A.F.I.W.W.P.]"; Category="Fibonacci Codex Drops"; Type="Physical - Vintage Black Tee"; Price=29.00; Compare=39.00; Cost=13.50; Badge="CAP 233"; MediaType="IMAGE"; Accent="#e2a857" }
    @{ SKU="CDX-003"; Title="CDX-003 | Codex Drop [D.F.W.M.A.I.W.F.W.Y.]"; Category="Fibonacci Codex Drops"; Type="Physical - Vintage Black Tee"; Price=31.00; Compare=42.00; Cost=14.00; Badge="CAP 377"; MediaType="IMAGE"; Accent="#34d399" }
    @{ SKU="CDX-004"; Title="CDX-004 | Codex Drop [T.M.C.H.B.A.F.E.]"; Category="Fibonacci Codex Drops"; Type="Physical - Vintage Black Tee"; Price=34.00; Compare=45.00; Cost=14.50; Badge="CAP 610"; MediaType="IMAGE"; Accent="#38bdf8" }
    @{ SKU="CDX-005"; Title="CDX-005 | Codex Drop [I.J.W.T.G.T.F.H.]"; Category="Fibonacci Codex Drops"; Type="Physical - Vintage Black Tee"; Price=39.00; Compare=52.00; Cost=15.50; Badge="CAP 987"; MediaType="IMAGE"; Accent="#a78bfa" }
    @{ SKU="CDX-006"; Title="CDX-006 | Codex Drop [I.D.K.W.T.F.I.D.]"; Category="Fibonacci Codex Drops"; Type="Physical - Vintage Black Tee"; Price=47.00; Compare=60.00; Cost=16.50; Badge="CAP 1597"; MediaType="IMAGE"; Accent="#22d3ee" }
    @{ SKU="OS-TR-001"; Title="OS-TR-001 | 3-Card Quantum Alignment Reading"; Category="Tarot & Collective"; Type="Service - Digital Delivery"; Price=35.00; Compare=49.00; Cost=0.00; Badge="3-CARD"; MediaType="IMAGE"; Accent="#d4af37" }
    @{ SKU="OS-TR-002"; Title="OS-TR-002 | Oracle Systems Tarot Spread"; Category="Tarot & Collective"; Type="Service - Digital Delivery"; Price=45.00; Compare=60.00; Cost=0.00; Badge="SPREAD"; MediaType="IMAGE"; Accent="#2dd4bf" }
    @{ SKU="OS-TR-003"; Title="OS-TR-003 | Monthly Collective Frequency Pass"; Category="Tarot & Collective"; Type="Subscription - Digital"; Price=19.99; Compare=29.00; Cost=0.00; Badge="MONTHLY"; MediaType="IMAGE"; Accent="#00e5ff" }
    @{ SKU="OS-TR-AURA"; Title="OS-TR-AURA | 4K Aura & Tarot Render"; Category="4D/5D & 11D Suites"; Type="Service - 3D/4K Video"; Price=49.00; Compare=75.00; Cost=0.00; Badge="4K AURA"; MediaType="VIDEO"; Accent="#60a5fa" }
    @{ SKU="OS-DG-001"; Title="OS-DG-001 | Quantum Meditation & Focus Pack"; Category="Digital Vaults"; Type="Digital Download"; Price=24.00; Compare=35.00; Cost=0.00; Badge="AUDIO+PDF"; MediaType="IMAGE"; Accent="#818cf8" }
    @{ SKU="OS-DG-002"; Title="OS-DG-002 | 4D/5D Wallpaper & Overlay Vault"; Category="Digital Vaults"; Type="Digital Download"; Price=18.00; Compare=28.00; Cost=0.00; Badge="VAULT"; MediaType="IMAGE"; Accent="#38bdf8" }
    @{ SKU="OS-DG-003"; Title="OS-DG-003 | Tarot Archetype Field Manual"; Category="Digital Vaults"; Type="Digital Download"; Price=29.00; Compare=39.00; Cost=0.00; Badge="MANUAL"; MediaType="IMAGE"; Accent="#c68b59" }
    @{ SKU="OS-MR-001"; Title="OS-MR-001 | Tesseract Pullover Hoodie"; Category="POD Merch"; Type="Physical - Print on Demand"; Price=58.00; Compare=74.00; Cost=24.00; Badge="HOODIE"; MediaType="IMAGE"; Accent="#94a3b8" }
    @{ SKU="OS-MR-002"; Title="OS-MR-002 | Mobius Frequency 15oz Mug"; Category="POD Merch"; Type="Physical - Print on Demand"; Price=22.00; Compare=30.00; Cost=7.50; Badge="MUG"; MediaType="IMAGE"; Accent="#22d3ee" }
    @{ SKU="OS-MR-003"; Title="OS-MR-003 | Prime-Fibonacci XL Desk Mat"; Category="POD Merch"; Type="Physical - Print on Demand"; Price=39.00; Compare=52.00; Cost=14.00; Badge="900x400MM"; MediaType="IMAGE"; Accent="#eab308" }
    @{ SKU="OS-MR-004"; Title="OS-MR-004 | Metallic Sigil Sticker Pack"; Category="POD Merch"; Type="Physical - Print on Demand"; Price=14.00; Compare=20.00; Cost=3.20; Badge="6-PACK"; MediaType="IMAGE"; Accent="#f472b6" }
    @{ SKU="OS-WEB-897"; Title="OS-WEB-897 | Interactive Web Calculator Build"; Category="Systems & Retainers"; Type="Agency Service"; Price=897.00; Compare=1200.00; Cost=0.00; Badge="FIXED BUILD"; MediaType="IMAGE"; Accent="#4ade80" }
    @{ SKU="OS-SC-DEP"; Title="SovereignCore / M.O.N.D.A.Y. Architecture Deposit"; Category="Systems & Retainers"; Type="Consulting Deposit"; Price=2500.00; Compare=15000.00; Cost=0.00; Badge="DEPOSIT"; MediaType="IMAGE"; Accent="#06b6d4" }
    @{ SKU="OS-PN-DEP"; Title="Dedicated Pro_Node Hardware Deposit"; Category="Systems & Retainers"; Type="Enterprise Hardware Deposit"; Price=10000.00; Compare=49999.00; Cost=0.00; Badge="PRO_NODE"; MediaType="IMAGE"; Accent="#f59e0b" }
    @{ SKU="ORACLE-4K-11D"; Title="ORACLE-4K-11D | Commercial Studio Visual Suite"; Category="4D/5D & 11D Suites"; Type="Digital License"; Price=499.00; Compare=699.00; Cost=0.00; Badge="STUDIO 4K"; MediaType="VIDEO"; Accent="#3b82f6" }
    @{ SKU="ORACLE-4K-11D-PRO"; Title="ORACLE-4K-11D-PRO | Turnkey Creator & 1-of-1 Stack"; Category="4D/5D & 11D Suites"; Type="Digital License + Stack"; Price=1500.00; Compare=1950.00; Cost=0.00; Badge="1-OF-1 STACK"; MediaType="VIDEO"; Accent="#e879f9" }
)

$CatalogItems = foreach ($row in $CatalogDefs) {
    $sku = $row.SKU
    $localFile = @(".png",".jpg",".jpeg",".webp",".mp4") | ForEach-Object { Join-Path $OutputDir "assets\$sku$_" } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if ($GenerateUniquePreviews) {
        $svg = "<svg xmlns='http://www.w3.org/2000/svg' width='640' height='360'><rect width='640' height='360' fill='#07090e'/><circle cx='320' cy='180' r='110' fill='none' stroke='$($row.Accent)' stroke-width='2'/><text x='28' y='48' fill='$($row.Accent)' font-family='Segoe UI,Arial' font-size='18'>$sku</text><text x='28' y='326' fill='#e6edf7' font-family='Segoe UI,Arial' font-size='15'>$($row.Badge)</text></svg>"
        [System.IO.File]::WriteAllText((Join-Path $OutputDir "previews\$sku.svg"), $svg, $Utf8Bom)
    }
    [PSCustomObject][ordered]@{
        SKU=$sku; Title=$row.Title; Category=$row.Category; ProductType=$row.Type; Price=[double]$row.Price
        CompareAtPrice=[double]$row.Compare; CostEstimate=[double]$row.Cost; MediaType=$row.MediaType; BadgeText=$row.Badge
        CdnUrl=$(if ($CdnKnown.ContainsKey($sku)) { $CdnKnown[$sku] } else { "" })
        LocalAssetPath=$(if ($localFile) { $localFile } else { "" })
    }
}

$doc = [ordered]@{ generated_at=(Get-Date).ToString("o"); owner="Thomas Toomer"; entity_type="Sole Proprietorship"; items=$CatalogItems }
[System.IO.File]::WriteAllText((Join-Path $OutputDir "json\oracle_master_catalog.json"), ($doc | ConvertTo-Json -Depth 8), $Utf8Bom)

$cards = foreach ($it in $CatalogItems) {
    $src = if ($it.LocalAssetPath) { "../assets/" + [System.IO.Path]::GetFileName($it.LocalAssetPath) } elseif ($it.CdnUrl) { $it.CdnUrl } else { "../previews/$($it.SKU).svg" }
    "<article class='card'><img src='$src' alt='$($it.Title)' loading='lazy'/><div>$($it.SKU) - $($it.BadgeText)</div><h3>$($it.Title)</h3><div>USD $(('{0:N2}' -f $it.Price))</div></article>"
}
$html = "<!doctype html><html><head><meta charset='utf-8'/><style>body{background:#07090e;color:#e6edf7;font-family:Segoe UI,Arial;padding:20px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}.card{background:#0e131d;border:1px solid #1f2a3d;border-radius:10px;padding:12px}img{width:100%;height:170px;object-fit:cover;border-radius:6px}</style></head><body><h1>Oracle Systems ($($CatalogItems.Count))</h1><div class='grid'>$($cards -join '')</div></body></html>"
$htmlPath = Join-Path $OutputDir "designs\oracle_catalog_preview.html"
[System.IO.File]::WriteAllText($htmlPath, $html, $Utf8Bom)

$StatePath = Join-Path $OutputDir "json\media_state.json"
$MediaState = @{}
if (Test-Path -LiteralPath $StatePath) {
    foreach ($p in ((Get-Content -Raw -LiteralPath $StatePath | ConvertFrom-Json).PSObject.Properties)) { $MediaState[$p.Name] = [string]$p.Value }
}

if ($VerifyCdn -or $ApplyShopifyMedia) {
    $audit = foreach ($it in $CatalogItems) {
        if (-not $it.CdnUrl) { continue }
        try {
            $r = Invoke-WithRetry -Label "HEAD $($it.SKU)" -Retries $MaxRetries -Action { Invoke-WebRequest -Uri $it.CdnUrl -Method Head -TimeoutSec 20 -UseBasicParsing }
            [PSCustomObject]@{ sku=$it.SKU; url=$it.CdnUrl; code=[int]$r.StatusCode; contentType=[string]($r.Headers["Content-Type"] | Select-Object -First 1) }
        } catch {
            [PSCustomObject]@{ sku=$it.SKU; url=$it.CdnUrl; code=0; contentType=$_.Exception.Message }
        }
    }
    [System.IO.File]::WriteAllText((Join-Path $OutputDir "json\media_audit_report.json"), ($audit | ConvertTo-Json -Depth 4), $Utf8Bom)
}

if ($ApplyShopifyMedia -and -not [string]::IsNullOrWhiteSpace($AccessToken)) {
    $endpoint = "https://$ShopDomain/admin/api/$ApiVersion/graphql.json"
    $headers  = @{ "X-Shopify-Access-Token" = $AccessToken; "Content-Type" = "application/json" }
    foreach ($it in $CatalogItems) {
        $key = "$ShopDomain|$($it.SKU)"
        $hash = if ($UploadLocalAssets -and $it.LocalAssetPath) { Get-OracleFileSha256 -FilePath $it.LocalAssetPath } else { Get-OracleStringSha256 -Text "$($it.SKU)|$($it.CdnUrl)" }
        if (-not $ForceMediaSync -and $MediaState.ContainsKey($key) -and $MediaState[$key] -eq $hash) { Write-OracleLog "DEDUPE SKIP $($it.SKU)"; continue }
        Write-OracleLog "READY TO SYNC $($it.SKU) ($hash)" "INFO"
    }
}

Write-OracleLog "Catalog built ($($CatalogItems.Count) items). Log: $LogPath" "SUCCESS"
if ($LaunchPreview) { Start-Process msedge.exe ("file:///" + ($htmlPath -replace '\\','/')) }