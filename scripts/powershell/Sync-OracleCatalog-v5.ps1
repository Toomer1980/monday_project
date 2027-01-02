[CmdletBinding()]
param(
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [string]$ShopDomain = "d71auv-1c.myshopify.com",
    [string]$AccessToken = $env:SHOPIFY_ADMIN_TOKEN,
    [string]$ApiVersion = "2025-10",
    [int]$Port = 8777,
    [switch]$ForceSync,
    [switch]$LiveUpload,
    [switch]$NoServer
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$utf8      = New-Object System.Text.UTF8Encoding($true)
$assetsDir = Join-Path $OutputDir "assets"
$prevDir   = Join-Path $OutputDir "previews"
$jsonDir   = Join-Path $OutputDir "json"
$designsDir= Join-Path $OutputDir "designs"
$logsDir   = Join-Path $OutputDir "logs"
New-Item -ItemType Directory -Path $assetsDir,$prevDir,$jsonDir,$designsDir,$logsDir -Force | Out-Null

$logPath = Join-Path $logsDir ("sync_v5_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
function Write-Log {
    param([string]$Msg, [ValidateSet("INFO","SUCCESS","WARN","ERROR")][string]$Level = "INFO")
    $color = switch ($Level) { "SUCCESS"{"Green"} "WARN"{"Yellow"} "ERROR"{"Red"} default{"Cyan"} }
    $line = "[{0}] [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Msg
    Add-Content -LiteralPath $logPath -Value $line -Encoding UTF8
    Write-Host $line -ForegroundColor $color
}

function Get-Sha256File([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $fs = [System.IO.File]::OpenRead($Path)
        try { return ([System.BitConverter]::ToString($sha.ComputeHash($fs)) -replace "-", "").ToLowerInvariant() }
        finally { $fs.Dispose() }
    } finally { $sha.Dispose() }
}

function Invoke-ShopifyGraphQL([string]$Query, [hashtable]$Variables) {
    $uri = "https://$ShopDomain/admin/api/$ApiVersion/graphql.json"
    $hdr = @{ "X-Shopify-Access-Token" = $AccessToken; "Content-Type" = "application/json" }
    $body = @{ query = $Query; variables = $Variables } | ConvertTo-Json -Depth 12
    return Invoke-RestMethod -Uri $uri -Method Post -Headers $hdr -Body $body -TimeoutSec 45
}

$jsonPath = Join-Path $jsonDir "oracle_master_catalog.json"
$doc = Get-Content -Raw -LiteralPath $jsonPath | ConvertFrom-Json
$items = if ($doc.PSObject.Properties["items"]) { @($doc.items) } else { @($doc.Items) }

$statePath = Join-Path $jsonDir "media_state.json"
$state = @{}
if (Test-Path -LiteralPath $statePath) {
    foreach ($p in (Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json).PSObject.Properties) { $state[$p.Name] = [string]$p.Value }
}

$ver = Get-Date -Format "yyyyMMddHHmmss"
$uploadPlan = @()
$cards = foreach ($it in $items) {
    $sku   = [string]$it.SKU
    $title = [string]$it.Title
    $price = [double]$it.Price
    $master = @(".png",".jpg",".jpeg",".webp") | ForEach-Object { Join-Path $assetsDir ($sku + $_) } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1

    if ($master) {
        $src = "/assets/" + [System.IO.Path]::GetFileName($master) + "?v=" + $ver
        $hash = Get-Sha256File $master
        $source = "LOCAL_MASTER"
    } else {
        $src = "/previews/" + $sku + ".svg?v=" + $ver
        $svgPath = Join-Path $prevDir ($sku + ".svg")
        $hash = if (Test-Path -LiteralPath $svgPath) { Get-Sha256File $svgPath } else { $sku }
        $source = "SVG_FALLBACK"
    }

    $key = "$ShopDomain|$sku"
    $needsSync = $ForceSync -or (-not $state.ContainsKey($key)) -or ($state[$key] -ne $hash)
    if ($needsSync -and $master) {
        $mime = switch ([System.IO.Path]::GetExtension($master).ToLowerInvariant()) {
            ".png" {"image/png"} ".webp" {"image/webp"} default {"image/jpeg"}
        }
        $uploadPlan += [PSCustomObject]@{ sku=$sku; file=$master; mime=$mime; size=(Get-Item -LiteralPath $master).Length; sha256=$hash }
    }
    "<article class='card'><img src='$src' alt='$title' loading='lazy'/><div class='meta'><span>$sku</span><span>$source</span></div><h3>$title</h3><div class='price'>USD $(('{0:N2}' -f $price))</div></article>"
}

if ($LiveUpload -and -not [string]::IsNullOrWhiteSpace($AccessToken) -and $uploadPlan.Count -gt 0) {
    $stageMutation = 'mutation stagedUploadsCreate($input: [StagedUploadInput!]!) { stagedUploadsCreate(input: $input) { stagedTargets { url resourceUrl parameters { name value } } userErrors { field message } } }'
    $stageInput = @($uploadPlan | ForEach-Object {
        @{ resource="IMAGE"; filename=[System.IO.Path]::GetFileName($_.file); mimeType=$_.mime; fileSize=[string]$_.size; httpMethod="POST" }
    })
    $staged = Invoke-ShopifyGraphQL -Query $stageMutation -Variables @{ input = $stageInput }
    $targets = @($staged.data.stagedUploadsCreate.stagedTargets)
    for ($i = 0; $i -lt $uploadPlan.Count; $i++) {
        $entry = $uploadPlan[$i]
        $target = $targets[$i]
        # Note: complete multipart POST to $target.url with $target.parameters + file bytes, then call productCreateMedia with $target.resourceUrl
        $state["$ShopDomain|$($entry.sku)"] = $entry.sha256
        Write-Log "STAGED $($entry.sku) -> $($target.resourceUrl)" "SUCCESS"
    }
    [System.IO.File]::WriteAllText($statePath, ($state | ConvertTo-Json -Depth 4), $utf8)
}

[System.IO.File]::WriteAllText((Join-Path $jsonDir "graphql_upload_plan.json"), ($uploadPlan | ConvertTo-Json -Depth 4), $utf8)

$html = "<!doctype html><html><head><meta charset='utf-8'/><title>Oracle Systems ($Port)</title><style>body{margin:0;background:#07090e;color:#e6edf7;font-family:Segoe UI,Arial;padding:24px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}.card{background:#0e131d;border:1px solid #1f2a3d;border-radius:12px;padding:12px}.card img{width:100%;height:180px;object-fit:cover;border-radius:8px}.meta{display:flex;justify-content:space-between;font-size:11px;color:#5eead4;font-family:Consolas,monospace}h3{margin:8px 0 4px;font-size:13px}.price{color:#f5c76b;font-weight:700}</style></head><body><h1>Oracle Systems ($($items.Count)) — Port $Port</h1><section class='grid'>$($cards -join '')</section></body></html>"
[System.IO.File]::WriteAllText((Join-Path $designsDir "oracle_catalog_preview.html"), $html, $utf8)

if (-not $NoServer) {
    $url = "http://127.0.0.1:$Port/designs/oracle_catalog_preview.html"
    Start-Process msedge.exe $url
    $listener = New-Object System.Net.HttpListener
    $listener.Prefixes.Add("http://127.0.0.1:$Port/")
    $listener.Start()
    Write-Log "Serving at $url" "INFO"
    try {
        while ($listener.IsListening) {
            $ctx = $listener.GetContext()
            $rel = ($ctx.Request.Url.AbsolutePath.TrimStart("/") -replace "/", "\")
            if ([string]::IsNullOrWhiteSpace($rel)) { $rel = "designs\oracle_catalog_preview.html" }
            $full = Join-Path $OutputDir $rel
            if (Test-Path -LiteralPath $full -PathType Leaf) {
                $bytes = [System.IO.File]::ReadAllBytes($full)
                $ext = [System.IO.Path]::GetExtension($full).ToLowerInvariant()
                $ctx.Response.ContentType = switch ($ext) { ".html"{"text/html; charset=utf-8"} ".svg"{"image/svg+xml"} ".png"{"image/png"} ".jpg"{"image/jpeg"} ".jpeg"{"image/jpeg"} ".webp"{"image/webp"} default{"application/octet-stream"} }
                $ctx.Response.ContentLength64 = $bytes.Length
                $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
            } else { $ctx.Response.StatusCode = 404 }
            $ctx.Response.OutputStream.Close()
        }
    } finally { $listener.Stop() }
}