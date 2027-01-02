[CmdletBinding()]
param(
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [string]$ShopDomain = "d71auv-1c.myshopify.com",
    [string]$AccessToken = $env:SHOPIFY_ADMIN_TOKEN,
    [string]$ApiVersion = "2025-10",
    [int]$Port = 8766,
    [switch]$ForceSync,
    [switch]$NoServer
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$utf8Bom = New-Object System.Text.UTF8Encoding($true)
$assetsDir  = Join-Path $OutputDir "assets"
$prevDir    = Join-Path $OutputDir "previews"
$jsonDir    = Join-Path $OutputDir "json"
$designsDir = Join-Path $OutputDir "designs"
$logsDir    = Join-Path $OutputDir "logs"

foreach ($d in @($assetsDir, $prevDir, $jsonDir, $designsDir, $logsDir)) {
    if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
}

$logPath = Join-Path $logsDir ("sync_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
function Write-Log {
    param([string]$Msg, [string]$Level = "INFO")
    $validColors = @("Black","DarkBlue","DarkGreen","DarkCyan","DarkRed","DarkMagenta","DarkYellow","Gray","DarkGray","Blue","Green","Cyan","Red","Magenta","Yellow","White")
    $color = switch ($Level) {
        "SUCCESS" { "Green" }
        "WARN"    { "Yellow" }
        "ERROR"   { "Red" }
        default   { "Cyan" }
    }
    if ($validColors -notcontains $color) { $color = "White" }
    $line = "[{0}] [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Msg
    Add-Content -LiteralPath $logPath -Value $line -Encoding UTF8
    Write-Host $line -ForegroundColor $color
}

function Get-FileSha256 {
    param([string]$Path)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $fs = [System.IO.File]::OpenRead($Path)
        try { return ([System.BitConverter]::ToString($sha.ComputeHash($fs)) -replace "-", "").ToLowerInvariant() }
        finally { $fs.Dispose() }
    } finally { $sha.Dispose() }
}

function Get-TextSha256 {
    param([string]$Text)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return ([System.BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Text))) -replace "-", "").ToLowerInvariant() }
    finally { $sha.Dispose() }
}

$jsonPath = Join-Path $jsonDir "oracle_master_catalog.json"
if (-not (Test-Path -LiteralPath $jsonPath)) { throw "Missing catalog JSON: $jsonPath" }

$catalogDoc = Get-Content -Raw -LiteralPath $jsonPath | ConvertFrom-Json
$items = if ($catalogDoc.PSObject.Properties["items"]) { @($catalogDoc.items) } else { @($catalogDoc.Items) }

$statePath = Join-Path $jsonDir "media_state.json"
$state = @{}
if (Test-Path -LiteralPath $statePath) {
    foreach ($p in (Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json).PSObject.Properties) {
        $state[$p.Name] = [string]$p.Value
    }
}

$ver = Get-Date -Format "yyyyMMddHHmmss"
$syncQueue = @()
$cards = foreach ($it in $items) {
    $sku   = [string]$it.SKU
    $title = [string]$it.Title
    $badge = if ($it.PSObject.Properties["BadgeText"] -and $it.BadgeText) { [string]$it.BadgeText } else { "SKU" }
    $price = [double]$it.Price

    $masterFile = @(".png",".jpg",".jpeg",".webp") |
        ForEach-Object { Join-Path $assetsDir ($sku + $_) } |
        Where-Object { Test-Path -LiteralPath $_ } |
        Select-Object -First 1

    if ($masterFile) {
        $relSrc = "/assets/" + [System.IO.Path]::GetFileName($masterFile) + "?v=" + $ver
        $hash   = Get-FileSha256 -Path $masterFile
        $source = "LOCAL_MASTER"
    } else {
        $cdnUrl = if ($it.PSObject.Properties["CdnUrl"] -and $it.CdnUrl) { [string]$it.CdnUrl } else { "" }
        if ($cdnUrl) {
            $relSrc = $cdnUrl
            $hash   = Get-TextSha256 -Text ($sku + "|" + $cdnUrl)
            $source = "CDN"
        } else {
            $relSrc = "/previews/" + $sku + ".svg?v=" + $ver
            $svgPath = Join-Path $prevDir ($sku + ".svg")
            $hash   = if (Test-Path -LiteralPath $svgPath) { Get-FileSha256 -Path $svgPath } else { Get-TextSha256 -Text $sku }
            $source = "SVG_FALLBACK"
        }
    }

    $stateKey = "$ShopDomain|$sku"
    $alreadySynced = (-not $ForceSync) -and $state.ContainsKey($stateKey) -and ($state[$stateKey] -eq $hash)
    if (-not $alreadySynced) {
        $syncQueue += [PSCustomObject]@{ sku=$sku; source=$source; sha256=$hash; file=$(if ($masterFile) { $masterFile } else { "" }) }
        if (-not [string]::IsNullOrWhiteSpace($AccessToken)) {
            $state[$stateKey] = $hash
        }
    }

    "<article class='card'><img src='$relSrc' alt='$title' loading='lazy'/><div class='meta'><span>$sku</span><span>$source</span></div><h3>$title</h3><div class='price'>USD $(('{0:N2}' -f $price)) <small>$badge</small></div></article>"
}

[System.IO.File]::WriteAllText($statePath, ($state | ConvertTo-Json -Depth 4), $utf8Bom)
[System.IO.File]::WriteAllText((Join-Path $jsonDir "sha256_sync_queue.json"), ($syncQueue | ConvertTo-Json -Depth 4), $utf8Bom)

$html = @"
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Oracle Systems ($($items.Count))</title>
  <style>
    body{margin:0;background:#07090e;color:#e6edf7;font-family:Segoe UI,Arial,sans-serif;padding:24px}
    .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}
    .card{background:#0e131d;border:1px solid #1f2a3d;border-radius:12px;padding:12px;display:flex;flex-direction:column;gap:8px}
    .card img{width:100%;height:180px;object-fit:cover;border-radius:8px;background:#07090e}
    .meta{display:flex;justify-content:space-between;font-size:11px;color:#5eead4;font-family:Consolas,monospace}
    h3{margin:0;font-size:13px;line-height:1.35}
    .price{color:#f5c76b;font-weight:700;font-size:13px}
    small{color:#94a3b8;font-weight:400;margin-left:6px}
  </style>
</head>
<body>
  <h1>Oracle Systems ($($items.Count)) — Masters-First Preview</h1>
  <section class="grid">$($cards -join "`n")</section>
</body>
</html>
"@
$htmlPath = Join-Path $designsDir "oracle_catalog_preview.html"
[System.IO.File]::WriteAllText($htmlPath, $html, $utf8Bom)

Write-Log "Queued $($syncQueue.Count) SHA-256 items. Log: $logPath" "SUCCESS"

if (-not $NoServer) {
    $url = "http://127.0.0.1:$Port/designs/oracle_catalog_preview.html"
    Start-Process msedge.exe $url
    $listener = New-Object System.Net.HttpListener
    $listener.Prefixes.Add("http://127.0.0.1:$Port/")
    $listener.Start()
    Write-Log "Serving $OutputDir at http://127.0.0.1:$Port/ (Ctrl+C to stop)" "INFO"
    try {
        while ($listener.IsListening) {
            $ctx = $listener.GetContext()
            $rel = ($ctx.Request.Url.AbsolutePath.TrimStart("/") -replace "/", "\")
            if ([string]::IsNullOrWhiteSpace($rel)) { $rel = "designs\oracle_catalog_preview.html" }
            $full = Join-Path $OutputDir $rel
            if (Test-Path -LiteralPath $full -PathType Leaf) {
                $bytes = [System.IO.File]::ReadAllBytes($full)
                $ext = [System.IO.Path]::GetExtension($full).ToLowerInvariant()
                $ctx.Response.ContentType = switch ($ext) {
                    ".html" { "text/html; charset=utf-8" }
                    ".svg"  { "image/svg+xml" }
                    ".png"  { "image/png" }
                    ".jpg"  { "image/jpeg" }
                    ".jpeg" { "image/jpeg" }
                    ".webp" { "image/webp" }
                    ".json" { "application/json; charset=utf-8" }
                    default { "application/octet-stream" }
                }
                $ctx.Response.ContentLength64 = $bytes.Length
                $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
            } else {
                $ctx.Response.StatusCode = 404
            }
            $ctx.Response.OutputStream.Close()
        }
    } finally {
        $listener.Stop()
    }
}