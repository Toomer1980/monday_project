[CmdletBinding()]
param(
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [int]$Port = 8766
)
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$items = @(
    @{ SKU="CDX-001"; Title="Codex Drop [S.T.F.U.A.M.Y.O.F.B.]"; Cat="Codex Drops"; Price=28.00; Cmp=38.00; Badge="CAP 144"; Mode=0 }
    @{ SKU="CDX-002"; Title="Codex Drop [W.I.T.A.F.I.W.W.P.]"; Cat="Codex Drops"; Price=29.00; Cmp=39.00; Badge="CAP 233"; Mode=1 }
    @{ SKU="CDX-003"; Title="Codex Drop [D.F.W.M.A.I.W.F.W.Y.]"; Cat="Codex Drops"; Price=31.00; Cmp=42.00; Badge="CAP 377"; Mode=2 }
    @{ SKU="CDX-004"; Title="Codex Drop [T.M.C.H.B.A.F.E.]"; Cat="Codex Drops"; Price=34.00; Cmp=45.00; Badge="CAP 610"; Mode=3 }
    @{ SKU="CDX-005"; Title="Codex Drop [I.J.W.T.G.T.F.H.]"; Cat="Codex Drops"; Price=39.00; Cmp=52.00; Badge="CAP 987"; Mode=4 }
    @{ SKU="CDX-006"; Title="Codex Drop [I.D.K.W.T.F.I.D.]"; Cat="Codex Drops"; Price=47.00; Cmp=60.00; Badge="CAP 1597"; Mode=5 }
    @{ SKU="OS-TR-001"; Title="3-Card Quantum Alignment Reading"; Cat="Tarot & Aura"; Price=35.00; Cmp=49.00; Badge="3-CARD"; Mode=6 }
    @{ SKU="OS-TR-002"; Title="Celtic Cross Matrix Reading"; Cat="Tarot & Aura"; Price=85.00; Cmp=110.00; Badge="10-CARD"; Mode=7 }
    @{ SKU="OS-TR-003"; Title="Monthly Collective Frequency Pass"; Cat="Tarot & Aura"; Price=19.99; Cmp=29.99; Badge="MONTHLY"; Mode=8 }
    @{ SKU="OS-TR-AURA"; Title="4K Aura & Tarot Render"; Cat="Tarot & Aura"; Price=49.00; Cmp=69.00; Badge="4K AURA"; Mode=9 }
    @{ SKU="OS-DG-001"; Title="Quantum Meditation & Focus Pack"; Cat="11D Suites"; Price=24.00; Cmp=39.00; Badge="AUDIO+PDF"; Mode=10 }
    @{ SKU="OS-DG-002"; Title="4D/5D Wallpaper & Overlay Vault"; Cat="11D Suites"; Price=18.00; Cmp=28.00; Badge="25 ASSETS"; Mode=11 }
    @{ SKU="OS-DG-003"; Title="Tarot Archetype Field Manual"; Cat="11D Suites"; Price=29.00; Cmp=45.00; Badge="MANUAL"; Mode=12 }
    @{ SKU="ORACLE-4K-11D"; Title="Commercial Studio Visual Suite"; Cat="11D Suites"; Price=499.00; Cmp=699.00; Badge="STUDIO 4K"; Mode=13 }
    @{ SKU="ORACLE-4K-11D-PRO"; Title="Turnkey Creator & 1-of-1 Stack"; Cat="11D Suites"; Price=1500.00; Cmp=1950.00; Badge="1-OF-1"; Mode=14 }
    @{ SKU="OS-MR-001"; Title="Tesseract Pullover Hoodie"; Cat="POD Merch"; Price=58.00; Cmp=68.00; Badge="HOODIE"; Mode=15 }
    @{ SKU="OS-MR-002"; Title="Mobius Frequency 15oz Mug"; Cat="POD Merch"; Price=22.00; Cmp=28.00; Badge="15OZ MUG"; Mode=16 }
    @{ SKU="OS-MR-003"; Title="Prime-Fibonacci XL Desk Mat"; Cat="POD Merch"; Price=39.00; Cmp=49.00; Badge="900X400"; Mode=17 }
    @{ SKU="OS-MR-004"; Title="Metallic Sigil Sticker Pack"; Cat="POD Merch"; Price=14.00; Cmp=18.00; Badge="6-PACK"; Mode=18 }
    @{ SKU="OS-WEB-897"; Title="Interactive Web Calculator Build"; Cat="Systems"; Price=897.00; Cmp=1200.00; Badge="FIXED"; Mode=19 }
    @{ SKU="OS-SC-DEP"; Title="SovereignCore / M.O.N.D.A.Y. Deposit"; Cat="Systems"; Price=2500.00; Cmp=15000.00; Badge="15K+/60K+"; Mode=20 }
    @{ SKU="OS-PN-DEP"; Title="Dedicated Pro_Node Hardware Deposit"; Cat="Systems"; Price=10000.00; Cmp=49999.00; Badge="PRO_NODE"; Mode=21 }
)

$v = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$assetsDir = Join-Path $OutputDir "assets"

$cards = foreach ($it in $items) {
    $png = Join-Path $assetsDir "$($it.SKU).png"
    $hasPng = Test-Path $png
    $mediaHtml = if ($hasPng) {
        "<img src='../assets/$($it.SKU).png?v=$v' alt='$($it.SKU)' loading='lazy'>"
    } else {
        "<canvas class='stage11d' data-mode='$($it.Mode)' data-sku='$($it.SKU)' width='640' height='480'></canvas>"
    }
    "<article class='card' data-cat='$($it.Cat)'>" +
      "<div class='media'>$mediaHtml<span class='pill'>$($it.Badge)</span></div>" +
      "<div class='body'>" +
        "<div class='meta'>$($it.SKU) · $($it.Cat)</div>" +
        "<h2>$($it.Title)</h2>" +
        "<div class='price'>USD $('{0:N2}' -f $it.Price) <span class='cmp'>USD $('{0:N2}' -f $it.Cmp)</span></div>" +
      "</div>" +
    "</article>"
}

$html = @"
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Oracle Systems — 11D Catalog Showcase</title>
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
  .price { margin-top:auto; padding-top:8px; font-size:14px; font-weight:700; color:#d8b88a; }
  .cmp { font-size:12px; color:#64748b; text-decoration:line-through; font-weight:400; margin-left:6px; }
</style>
</head>
<body>
<header>
  <h1>ORACLE SYSTEMS // 11D CATALOG (22 SKUS)</h1>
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
function drawStage(cv, t) {
  const ctx = cv.getContext('2d');
  const w = cv.width, h = cv.height;
  const mode = Number(cv.dataset.mode || 0);
  const hueA = (mode * 29 + 185) % 360;
  const hueB = (hueA + 155) % 360;

  const grad = ctx.createRadialGradient(w*0.5, h*0.5, 20, w*0.5, h*0.5, w*0.65);
  grad.addColorStop(0, `hsla(${hueA}, 90%, 58%, 0.28)`);
  grad.addColorStop(0.55, `hsla(${hueB}, 75%, 35%, 0.14)`);
  grad.addColorStop(1, '#06080e');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  ctx.save();
  ctx.translate(w/2, h/2);
  const rings = 5 + (mode % 4);
  for (let i = 1; i <= rings; i++) {
    ctx.save();
    ctx.rotate(t * (0.18 + mode * 0.015) * (i % 2 ? 1 : -1) + i * 0.5);
    ctx.strokeStyle = `hsla(${i % 2 ? hueA : hueB}, 88%, 62%, ${0.22 + i * 0.05})`;
    ctx.lineWidth = 1.6;
    const rx = (i / rings) * w * 0.36;
    const ry = rx * (0.42 + 0.28 * Math.sin(mode + i));
    ctx.beginPath();
    ctx.ellipse(0, 0, rx, ry, (mode * 0.35), 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }
  ctx.restore();
}

let last = 0;
function loop(now) {
  if (now - last > 66) { // ~15fps lightweight 11D stage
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

$htmlPath = Join-Path $OutputDir "designs\oracle_catalog_11d.html"
[System.IO.File]::WriteAllText($htmlPath, $html, (New-Object System.Text.UTF8Encoding($true)))
[System.IO.File]::WriteAllText((Join-Path $OutputDir "json\oracle_master_catalog.json"), ($items | ConvertTo-Json -Depth 4), (New-Object System.Text.UTF8Encoding($true)))

Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='python3.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match "http\.server.*$Port" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

Start-Process python -ArgumentList "-m http.server $Port --directory `"$OutputDir`"" -WindowStyle Minimized
Start-Sleep -Seconds 1
Start-Process msedge.exe "http://127.0.0.1:$Port/designs/oracle_catalog_11d.html?v=$v"