$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add('http://127.0.0.1:8799/')
$listener.Start()
Write-Host 'Oracle Catalog Server LIVE on http://127.0.0.1:8799/' -ForegroundColor Green
try {
    while ($listener.IsListening) {
        $ctx = $listener.GetContext()
        $ctx.Response.Headers.Add('Cache-Control', 'no-store, no-cache, must-revalidate')
        $rel = ($ctx.Request.Url.AbsolutePath.TrimStart('/') -replace '/', '\')
        if ([string]::IsNullOrWhiteSpace($rel)) { $rel = 'designs\oracle_catalog_preview.html' }
        $full = [System.IO.Path]::GetFullPath((Join-Path 'C:\OracleSystems\Catalog' $rel))
        $root = [System.IO.Path]::GetFullPath('C:\OracleSystems\Catalog')
        if ($full.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $full -PathType Leaf)) {
            $bytes = [System.IO.File]::ReadAllBytes($full)
            $ext = [System.IO.Path]::GetExtension($full).ToLowerInvariant()
            $ctx.Response.ContentType = switch ($ext) {
                '.html' { 'text/html; charset=utf-8' }
                '.png'  { 'image/png' }
                '.jpg'  { 'image/jpeg' }
                '.jpeg' { 'image/jpeg' }
                '.webp' { 'image/webp' }
                '.svg'  { 'image/svg+xml' }
                '.json' { 'application/json; charset=utf-8' }
                default { 'application/octet-stream' }
            }
            $ctx.Response.ContentLength64 = $bytes.Length
            $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
        } else {
            $ctx.Response.StatusCode = 404
        }
        $ctx.Response.OutputStream.Close()
    }
} finally {
    if ($null -ne $listener) { $listener.Dispose() }
}