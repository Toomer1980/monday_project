[CmdletBinding()]
param (
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [switch]$StartLocalServer,
    [int]$Port = 8766
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Stamp   = Get-Date -Format "yyyyMMdd_HHmmss"
$LogPath = Join-Path $OutputDir "logs\build_$Stamp.log"

function Write-Log {
    param([string]$Msg, [string]$Level = "INFO")
    $line = "[{0}] [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Msg
    Add-Content -Path $LogPath -Value $line -Encoding ASCII
    Write-Host $line
}

$Brand = [ordered]@{
    BusinessName = "Oracle Systems"
    Owner        = "Thomas Toomer"
    EntityType   = "Sole Proprietorship"
    VenmoHandle  = "@Toomerz"
    StoreDomain  = "f5rmkt-y1.myshopify.com"
}

$Items = @(
    @{ SKU="CDX-001"; Title="Codex Drop [S.T.F.U.A.M.Y.O.F.B.]"; Cat="Codex Drops"; Type="Physical"; Price=28.00; Cmp=38.00; Cost=13.50; Badge="CAP 144"; Desc="Superposition and observation states collector tee (cap 144)." }
    @{ SKU="CDX-002"; Title="Codex Drop [W.I.T.A.F.I.W.W.P.]"; Cat="Codex Drops"; Type="Physical"; Price=29.00; Cmp=39.00; Cost=13.50; Badge="CAP 233"; Desc="Boundary folding across space collector tee (cap 233)." }
    @{ SKU="CDX-003"; Title="Codex Drop [D.F.W.M.A.I.W.F.W.Y.]"; Cat="Codex Drops"; Type="Physical"; Price=31.00; Cmp=42.00; Cost=14.00; Badge="CAP 377"; Desc="Silent geometry into living signal collector tee (cap 377)." }
    @{ SKU="CDX-004"; Title="Codex Drop [T.M.C.H.B.A.F.E.]"; Cat="Codex Drops"; Type="Physical"; Price=34.00; Cmp=45.00; Cost=14.50; Badge="CAP 610"; Desc="Signal propagation and recognition collector tee (cap 610)." }
    @{ SKU="CDX-005"; Title="Codex Drop [I.J.W.T.G.T.F.H.]"; Cat="Codex Drops"; Type="Physical"; Price=39.00; Cmp=52.00; Cost=15.50; Badge="CAP 987"; Desc="Continuous edge inversion collector tee (cap 987)." }
    @{ SKU="CDX-006"; Title="Codex Drop [I.D.K.W.T.F.I.D.]"; Cat="Codex Drops"; Type="Physical"; Price=47.00; Cmp=60.00; Cost=16.50; Badge="CAP 1597"; Desc="Observer-driven code and loop reset collector tee (cap 1597)." }
    @{ SKU="OS-TR-001"; Title="3-Card Quantum Alignment Reading"; Cat="Tarot & Aura"; Type="Service"; Price=35.00; Cmp=49.00; Cost=0.00; Badge="3-CARD"; Desc="Three-card spread and quantum alignment breakdown." }
    @{ SKU="OS-TR-002"; Title="Celtic Cross Matrix Reading"; Cat="Tarot & Aura"; Type="Service"; Price=85.00; Cmp=110.00; Cost=0.00; Badge="10-CARD"; Desc="Full ten-card Celtic Cross matrix session." }
    @{ SKU="OS-TR-003"; Title="Monthly Collective Frequency Pass"; Cat="Tarot & Aura"; Type="Digital"; Price=19.99; Cmp=29.99; Cost=0.00; Badge="MONTHLY"; Desc="Recurring monthly collective guidance pass." }
    @{ SKU="OS-TR-AURA"; Title="4K Aura & Tarot Render"; Cat="Tarot & Aura"; Type="Digital"; Price=49.00; Cmp=69.00; Cost=0.00; Badge="4K AURA"; Desc="High-resolution aura and tarot visual artifact." }
    @{ SKU="OS-DG-001"; Title="Quantum Meditation & Focus Pack"; Cat="11D Suites"; Type="Digital"; Price=24.00; Cmp=39.00; Cost=0.00; Badge="AUDIO+PDF"; Desc="Guided audio sessions and focus field notes." }
    @{ SKU="OS-DG-002"; Title="4D/5D Wallpaper & Overlay Vault"; Cat="11D Suites"; Type="Digital"; Price=18.00; Cmp=28.00; Cost=0.00; Badge="25 ASSETS"; Desc="Wallpaper and overlay pack for desktop and mobile." }
    @{ SKU="OS-DG-003"; Title="Tarot Archetype Field Manual"; Cat="11D Suites"; Type="Digital"; Price=29.00; Cmp=45.00; Cost=0.00; Badge="MANUAL"; Desc="Reference manual for archetypal spreads." }
    @{ SKU="ORACLE-4K-11D"; Title="Commercial Studio Visual Suite"; Cat="11D Suites"; Type="License"; Price=499.00; Cmp=699.00; Cost=0.00; Badge="STUDIO 4K"; Desc="Commercial licensing for 4K studio visual loops." }
    @{ SKU="ORACLE-4K-11D-PRO"; Title="Turnkey Creator & 1-of-1 Stack"; Cat="11D Suites"; Type="License"; Price=1500.00; Cmp=1950.00; Cost=0.00; Badge="1-OF-1"; Desc="Full creator visual stack and commercial rights." }
    @{ SKU="OS-MR-001"; Title="Tesseract Pullover Hoodie"; Cat="POD Merch"; Type="Physical"; Price=58.00; Cmp=68.00; Cost=26.00; Badge="HOODIE"; Desc="Heavyweight pullover hoodie with tesseract print." }
    @{ SKU="OS-MR-002"; Title="Mobius Frequency 15oz Mug"; Cat="POD Merch"; Type="Physical"; Price=22.00; Cmp=28.00; Cost=7.50; Badge="15OZ MUG"; Desc="Ceramic 15oz mug with Mobius wrap." }
    @{ SKU="OS-MR-003"; Title="Prime-Fibonacci XL Desk Mat"; Cat="POD Merch"; Type="Physical"; Price=39.00; Cmp=49.00; Cost=14.00; Badge="900X400"; Desc="Extended desk mat with Fibonacci geometry." }
    @{ SKU="OS-MR-004"; Title="Metallic Sigil Sticker Pack"; Cat="POD Merch"; Type="Physical"; Price=14.00; Cmp=18.00; Cost=3.50; Badge="6-PACK"; Desc="Weather-resistant metallic sigil decals." }
    @{ SKU="OS-WEB-897"; Title="Interactive Web Calculator Build"; Cat="Systems"; Type="Service"; Price=897.00; Cmp=1200.00; Cost=0.00; Badge="FIXED"; Desc="Scoped interactive web calculator or quoting widget." }
    @{ SKU="OS-SC-DEP"; Title="SovereignCore / M.O.N.D.A.Y. Deposit"; Cat="Systems"; Type="Deposit"; Price=2500.00; Cmp=15000.00; Cost=0.00; Badge="15K+/60K+"; Desc="Initial deposit toward Standard (15K+) or Tier II (60K+) builds." }
    @{ SKU="OS-PN-DEP"; Title="Dedicated Pro_Node Hardware Deposit"; Cat="Systems"; Type="Deposit"; Price=10000.00; Cmp=49999.00; Cost=0.00; Badge="PRO_NODE"; Desc="Milestone deposit toward 49,999 Pro_Node hardware and stack deployment." }
)

$Catalog = foreach ($row in $Items) {
    $margin = if ($row.Price -gt 0) { [math]::Round((($row.Price - $row.Cost) / $row.Price) * 100, 1) } else { 0.0 }
    [ordered]@{
        SKU              = $row.SKU
        Title            = $row.Title
        Category         = $row.Cat
        ProductType      = $row.Type
        Price            = [double]$row.Price
        CompareAtPrice   = [double]$row.Cmp
        CostEstimate     = [double]$row.Cost
        MarginPercent    = $margin
        Badge            = $row.Badge
        Description      = $row.Desc
        Status           = "DRAFT"
    }
}

$jsonOut = [ordered]@{
    GeneratedAt = (Get-Date).ToString("o")
    Brand       = $Brand
    TotalItems  = $Catalog.Count
    Items       = $Catalog
}
$jsonPath = Join-Path $OutputDir "json\oracle_master_catalog.json"
$jsonOut | ConvertTo-Json -Depth 6 | Set-Content -Path $jsonPath -Encoding UTF8

$csvPath = Join-Path $OutputDir "csv\shopify_catalog_import.csv"
$Catalog | Select-Object SKU, Title, Category, ProductType, Price, CompareAtPrice, Status, Description |
    Export-Csv -Path $csvPath -NoTypeInformation -Encoding UTF8

$v = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$assetsDir = Join-Path $OutputDir "assets"

$cards = foreach ($it in $Catalog) {
    $pngPath = Join-Path $assetsDir ($it.SKU + ".png")
    $media = if (Test-Path $pngPath) {
        "<img src='../assets/$($it.SKU).png?v=$v' alt='$($it.SKU)' loading='lazy'>"
    } else {
        "<canvas class='stage11d' data-sku='$($it.SKU)' width='640' height='480'></canvas>"
    }
    "<article class='card' data-cat='$($it.Category)'>" +
      "<div class='media'>$media<span class='pill'>$($it.Badge)</span></div>" +
      "<div class='body'>" +
        "<div class='meta'>$($it.SKU) &middot; $($it.Category)</div>" +
        "<h2>$($it.Title)</h2>" +
        "<p class='desc'>$($it.Description)</p>" +
        "<div class='price'>USD $('{0:N2}' -f $it.Price) <span class='cmp'>USD $('{0:N2}' -f $it.CompareAtPrice)</span></div>" +
      "</div>" +
    "</article>"
}

$html = @"
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Oracle Systems - 22-SKU Catalog</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; background:#06080e; color:#e6edf7; font-family:Segoe UI,system-ui,sans-serif; padding:24px; }
  header { display:flex; flex-wrap:wrap; gap:12px; justify-content:space-between; align-items:center; border-bottom:1px solid #1e283d; padding-bottom:14px; margin-bottom:20px; }
  h1 { margin:0; font-size:18px; letter-spacing:0.1em; color:#d8b88a; }
  .tabs { display:flex; flex-wrap:wrap; gap:8px; }
  .tab { background:#101624; color:#cbd5e1; border:1px solid #243049; border-radius:999px; padding:6px 12px; font-size:12px; cursor:pointer; }
  .tab.active { border-color:#56d4ff; color:#56d4ff; background:#0c1d2e; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:16px; align-items:stretch; }
  .card { display:flex; flex-direction:column; background:#0e1420; border:1px solid #1f2a40; border-radius:14px; overflow:hidden; }
  .card.hidden { display:none; }
  .media { position:relative; aspect-ratio:4/3; background:#070a12; overflow:hidden; }
  .media img, .media canvas { width:100%; height:100%; object-fit:cover; display:block; }
  .pill { position:absolute; top:10px; left:10px; background:rgba(6,8,14,0.82); border:1px solid rgba(86,212,255,0.45); color:#56d4ff; font-size:11px; padding:3px 9px; border-radius:999px; }
  .body { display:flex; flex-direction:column; flex:1; padding:14px; gap:6px; }
  .meta { font-size:11px; color:#8fa2c2; text-transform:uppercase; letter-spacing:0.06em; }
  h2 { margin:0; font-size:14px; line-height:1.35; color:#f8fafc; }
  .desc { margin:0; font-size:12px; color:#94a3b8; line-height:1.4; }
  .price { margin-top:auto; padding-top:8px; font-size:14px; font-weight:700; color:#d8b88a; }
  .cmp { font-size:12px; color:#64748b; text-decoration:line-through; font-weight:400; margin-left:6px; }
</style>
</head>
<body>
<header>
  <h1>ORACLE SYSTEMS // 22-SKU CATALOG</h1>
  <div class="tabs" id="tabs">
    <button class="tab active" data-filter="ALL">All (22)</button>
    <button class="tab" data-filter="Codex Drops">Codex Drops</button>
    <button class="tab" data-filter="Tarot & Aura">Tarot & Aura</button>
    <button class="tab" data-filter="11D Suites">11D Suites</button>
    <button class="tab" data-filter="POD Merch">POD Merch</button>
    <button class="tab" data-filter="Systems">Systems</button>
  </div>
</header>
<main class="grid" id="grid">
$($cards -join "`n")
</main>
<script>
const tabs = document.querySelectorAll('.tab');
const cards = document.querySelectorAll('.card');
tabs.forEach(btn => btn.addEventListener('click', () => {
  tabs.forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  const f = btn.dataset.filter;
  cards.forEach(c => c.classList.toggle('hidden', f !== 'ALL' && c.dataset.cat !== f));
}));

const canvases = Array.from(document.querySelectorAll('canvas.stage11d'));
function hashCode(s) {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
  return h;
}
function drawStage(cv, t) {
  const ctx = cv.getContext('2d');
  const w = cv.width, h = cv.height;
  const seed = hashCode(cv.dataset.sku || 'SKU');
  const hueA = (seed % 360);
  const hueB = (hueA + 140) % 360;
  const grad = ctx.createRadialGradient(w*0.5, h*0.5, 16, w*0.5, h*0.5, w*0.65);
  grad.addColorStop(0, `hsla(${hueA}, 85%, 55%, 0.25)`);
  grad.addColorStop(0.6, `hsla(${hueB}, 70%, 32%, 0.14)`);
  grad.addColorStop(1, '#06080e');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  ctx.save();
  ctx.translate(w/2, h/2);
  for (let i = 1; i <= 5; i++) {
    ctx.save();
    ctx.rotate(t * (0.14 + (seed % 9) * 0.01) * (i % 2 ? 1 : -1) + i * 0.6);
    ctx.strokeStyle = `hsla(${i % 2 ? hueA : hueB}, 85%, 60%, ${0.22 + i * 0.05})`;
    ctx.lineWidth = 1.5;
    const rx = (i / 5) * w * 0.34;
    const ry = rx * (0.45 + 0.25 * Math.sin(seed + i));
    ctx.beginPath();
    ctx.ellipse(0, 0, rx, ry, (seed % 7) * 0.3, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }
  ctx.restore();
}
let last = 0;
function loop(now) {
  if (now - last > 80) {
    const t = now * 0.001;
    for (const cv of canvases) drawStage(cv, t);
    last = now;
  }
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
</script>
</body>
</html>
"@

$htmlPath = Join-Path $OutputDir "designs\oracle_catalog_preview.html"
[System.IO.File]::WriteAllText($htmlPath, $html, (New-Object System.Text.UTF8Encoding($true)))
Write-Log "Built 22-SKU JSON, CSV, and HTML preview." "SUCCESS"

if ($StartLocalServer) {
    Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='python3.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match "http\.server.*$Port" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Process python -ArgumentList "-m http.server $Port --directory `"$OutputDir`"" -WindowStyle Minimized
    Start-Sleep -Seconds 1
    Start-Process msedge.exe "http://127.0.0.1:$Port/designs/oracle_catalog_preview.html?v=$v"
}