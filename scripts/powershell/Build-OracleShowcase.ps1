[CmdletBinding()]
param(
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [int]$Port = 8766,
    [switch]$KeepExistingAssets
)
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$AssetsDir  = Join-Path $OutputDir "assets"
$DesignsDir = Join-Path $OutputDir "designs"

$Skus = @(
    @{ SKU="CDX-001"; Title="CDX-001 | Codex Drop [S.T.F.U.A.M.Y.O.F.B.]"; Cat="Codex Drops"; Price="28.00"; Cmp="38.00"; Badge="CAP 144"; Accent="cyan" }
    @{ SKU="CDX-002"; Title="CDX-002 | Codex Drop [W.I.T.A.F.I.W.W.P.]"; Cat="Codex Drops"; Price="29.00"; Cmp="39.00"; Badge="CAP 233"; Accent="bronze" }
    @{ SKU="CDX-003"; Title="CDX-003 | Codex Drop [D.F.W.M.A.I.W.F.W.Y.]"; Cat="Codex Drops"; Price="31.00"; Cmp="42.00"; Badge="CAP 377"; Accent="cyan" }
    @{ SKU="CDX-004"; Title="CDX-004 | Codex Drop [T.M.C.H.B.A.F.E.]"; Cat="Codex Drops"; Price="34.00"; Cmp="45.00"; Badge="CAP 610"; Accent="bronze" }
    @{ SKU="CDX-005"; Title="CDX-005 | Codex Drop [I.J.W.T.G.T.F.H.]"; Cat="Codex Drops"; Price="39.00"; Cmp="52.00"; Badge="CAP 987"; Accent="cyan" }
    @{ SKU="CDX-006"; Title="CDX-006 | Codex Drop [I.D.K.W.T.F.I.D.]"; Cat="Codex Drops"; Price="47.00"; Cmp="60.00"; Badge="CAP 1597"; Accent="bronze" }
    @{ SKU="OS-TR-001"; Title="OS-TR-001 | 3-Card Quantum Alignment Reading"; Cat="Tarot & Aura"; Price="35.00"; Cmp="49.00"; Badge="3-CARD"; Accent="bronze" }
    @{ SKU="OS-TR-002"; Title="OS-TR-002 | Celtic Cross Matrix Reading"; Cat="Tarot & Aura"; Price="85.00"; Cmp="110.00"; Badge="10-CARD"; Accent="cyan" }
    @{ SKU="OS-TR-003"; Title="OS-TR-003 | Monthly Collective Frequency Pass"; Cat="Tarot & Aura"; Price="19.99"; Cmp="29.99"; Badge="MONTHLY"; Accent="cyan" }
    @{ SKU="OS-TR-AURA"; Title="OS-TR-AURA | 4K Aura & Tarot Render"; Cat="Tarot & Aura"; Price="49.00"; Cmp="69.00"; Badge="4K AURA"; Accent="bronze" }
    @{ SKU="OS-DG-001"; Title="OS-DG-001 | Quantum Meditation & Focus Pack"; Cat="11D Suites"; Price="24.00"; Cmp="39.00"; Badge="AUDIO+PDF"; Accent="cyan" }
    @{ SKU="OS-DG-002"; Title="OS-DG-002 | 4D/5D Wallpaper & Overlay Vault"; Cat="11D Suites"; Price="18.00"; Cmp="28.00"; Badge="25 ASSETS"; Accent="bronze" }
    @{ SKU="OS-DG-003"; Title="OS-DG-003 | Tarot Archetype Field Manual"; Cat="11D Suites"; Price="29.00"; Cmp="45.00"; Badge="MANUAL"; Accent="bronze" }
    @{ SKU="ORACLE-4K-11D"; Title="ORACLE-4K-11D | Commercial Studio Visual Suite"; Cat="11D Suites"; Price="499.00"; Cmp="699.00"; Badge="STUDIO 4K"; Accent="cyan" }
    @{ SKU="ORACLE-4K-11D-PRO"; Title="ORACLE-4K-11D-PRO | Turnkey Creator & 1-of-1 Stack"; Cat="11D Suites"; Price="1500.00"; Cmp="1950.00"; Badge="1-OF-1"; Accent="bronze" }
    @{ SKU="OS-MR-001"; Title="OS-MR-001 | Tesseract Pullover Hoodie"; Cat="POD Merch"; Price="58.00"; Cmp="68.00"; Badge="HOODIE"; Accent="bronze" }
    @{ SKU="OS-MR-002"; Title="OS-MR-002 | Mobius Frequency 15oz Mug"; Cat="POD Merch"; Price="22.00"; Cmp="28.00"; Badge="15OZ MUG"; Accent="cyan" }
    @{ SKU="OS-MR-003"; Title="OS-MR-003 | Prime-Fibonacci XL Desk Mat"; Cat="POD Merch"; Price="39.00"; Cmp="49.00"; Badge="900X400"; Accent="bronze" }
    @{ SKU="OS-MR-004"; Title="OS-MR-004 | Metallic Sigil Sticker Pack"; Cat="POD Merch"; Price="14.00"; Cmp="18.00"; Badge="6-PACK"; Accent="cyan" }
    @{ SKU="OS-WEB-897"; Title="OS-WEB-897 | Interactive Web Calculator Build"; Cat="Systems"; Price="897.00"; Cmp="1200.00"; Badge="FIXED"; Accent="cyan" }
    @{ SKU="OS-SC-DEP"; Title="OS-SC-DEP | SovereignCore / M.O.N.D.A.Y. Deposit"; Cat="Systems"; Price="2500.00"; Cmp="15000.00"; Badge="15K+/60K+"; Accent="bronze" }
    @{ SKU="OS-PN-DEP"; Title="OS-PN-DEP | Dedicated Pro_Node Hardware Deposit"; Cat="Systems"; Price="10000.00"; Cmp="49999.00"; Badge="PRO_NODE"; Accent="cyan" }
)

$py = Join-Path $env:TEMP "oracle_editorial_renders.py"
@"
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out_dir = sys.argv[1]
keep = sys.argv[2] == "1"
items = [line.split("|") for line in sys.stdin.read().splitlines() if line.strip()]

W, H = 1200, 900
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u = xx / W
v = yy / H
cx = (xx - W * 0.52) / (W * 0.5)
cy = (yy - H * 0.50) / (H * 0.5)
r = np.sqrt(cx*cx + cy*cy)
ang = np.arctan2(cy, cx)

OBS = np.array([8.0, 11.0, 18.0], dtype=np.float32)
SLATE = np.array([22.0, 30.0, 46.0], dtype=np.float32)
CYAN = np.array([56.0, 212.0, 255.0], dtype=np.float32)
BRONZE = np.array([182.0, 142.0, 96.0], dtype=np.float32)

for idx, (sku, badge, accent) in enumerate(items):
    dst = os.path.join(out_dir, f"{sku}.png")
    if keep and os.path.exists(dst):
        continue
    seed = (idx + 1) * 2.3999632
    primary = CYAN if accent == "cyan" else BRONZE
    secondary = BRONZE if accent == "cyan" else CYAN

    # Studio backdrop gradient + diagonal light sweep
    sweep = np.clip(1.0 - np.abs((u * 0.7 + v * 0.5) - (0.55 + 0.12 * math.sin(seed))), 0.0, 1.0) ** 2.2
    bg = OBS[None, None, :] * (1.0 - 0.55 * v[..., None]) + SLATE[None, None, :] * (0.45 * sweep[..., None])

    # Sculpted volumetric light orb & rim caustics
    orb = np.exp(-((r - 0.42) ** 2) / 0.055)
    caustic = (0.5 + 0.5 * np.cos(ang * (3 + idx % 4) + r * 9.0 - seed)) ** 4.0
    band = np.exp(-((v - (0.35 + 0.30 * (0.5 + 0.5 * math.sin(seed)))) ** 2) / 0.012)

    # Off-axis bokeh spheres
    bokeh = np.zeros((H, W), dtype=np.float32)
    for k in range(5):
        bx = 0.2 + 0.6 * ((math.sin(seed * (k + 2.1)) * 0.5) + 0.5)
        by = 0.2 + 0.6 * ((math.cos(seed * (k + 3.7)) * 0.5) + 0.5)
        br = 0.08 + 0.07 * (k % 3)
        d2 = (u - bx)**2 + (v - by)*(v - by)*0.75
        bokeh += np.exp(-d2 / (br**2)) * 0.35

    rgb = bg
    rgb += primary[None, None, :]   * np.clip(orb * 0.75 + caustic * 0.38 + band * 0.35, 0.0, 1.2)[..., None]
    rgb += secondary[None, None, :] * np.clip(bokeh * 0.85 + (orb * caustic * 0.45), 0.0, 1.0)[..., None]

    # Filmic highlight rolloff + vignette
    rgb = 255.0 * (1.0 - np.exp(-np.clip(rgb, 0.0, 360.0) / 175.0))
    vig = np.clip(1.12 - 0.52 * (r ** 1.5), 0.18, 1.0)[..., None]
    img = Image.fromarray((rgb * vig).astype(np.uint8), mode="RGB")

    # Soft studio bloom + clean subtle border
    bloom = img.filter(ImageFilter.GaussianBlur(radius=14.0))
    img = Image.blend(img, bloom, 0.24)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, H-6, W, H], fill=tuple(primary.astype(int)))
    img.save(dst, optimize=True)

print("DONE_EDITORIAL_22")
"@ | Set-Content $py -Encoding ASCII

$payload = ($Skus | ForEach-Object { "{0}|{1}|{2}" -f $_.SKU, $_.Badge, $_.Accent }) -join "`n"
$payload | & python $py $AssetsDir ($(if ($KeepExistingAssets) { "1" } else { "0" }))

$v = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$cards = foreach ($s in $Skus) {
    "<article class='card'>" +
    "<div class='media'><img src='../assets/$($s.SKU).png?v=$v' alt='$($s.SKU)' loading='lazy'><span class='pill'>$($s.Badge)</span></div>" +
    "<div class='body'><div class='meta'>$($s.SKU) · $($s.Cat)</div><h2>$($s.Title)</h2><div class='price'>USD $($s.Price) <span class='cmp'>USD $($s.Cmp)</span></div></div>" +
    "</article>"
}

$html = @"
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Oracle Systems — 22-SKU Catalog</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; background:#07090F; color:#E6EDF7; font-family:Segoe UI,system-ui,sans-serif; padding:28px; }
  header { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:22px; border-bottom:1px solid #1E273B; padding-bottom:14px; }
  h1 { margin:0; font-size:20px; letter-spacing:0.08em; color:#D8B88A; font-weight:600; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:18px; align-items:stretch; }
  .card { display:flex; flex-direction:column; background:#101522; border:1px solid #212B42; border-radius:14px; overflow:hidden; }
  .media { position:relative; aspect-ratio:4/3; background:#090C14; overflow:hidden; }
  .media img { width:100%; height:100%; object-fit:cover; display:block; }
  .pill { position:absolute; top:10px; left:10px; background:rgba(7,9,15,0.78); border:1px solid rgba(124,232,255,0.35); color:#7CE8FF; font-size:11px; padding:3px 8px; border-radius:999px; letter-spacing:0.05em; }
  .body { display:flex; flex-direction:column; flex:1; padding:14px; gap:6px; }
  .meta { font-size:11px; color:#8FA2C2; text-transform:uppercase; letter-spacing:0.06em; }
  h2 { margin:0; font-size:14px; line-height:1.35; color:#F8FAFC; font-weight:600; }
  .price { margin-top:auto; padding-top:8px; font-size:14px; font-weight:700; color:#D8B88A; }
  .cmp { font-size:12px; color:#64748B; text-decoration:line-through; font-weight:400; margin-left:6px; }
</style>
</head>
<body>
  <header>
    <h1>ORACLE SYSTEMS // 22-SKU CATALOG</h1>
    <span style="font-size:12px;color:#64748B;">v=$v</span>
  </header>
  <main class="grid">
$($cards -join "`n")
  </main>
</body>
</html>
"@

$htmlPath = Join-Path $DesignsDir "oracle_catalog_preview.html"
[System.IO.File]::WriteAllText($htmlPath, $html, (New-Object System.Text.UTF8Encoding($true)))

Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='python3.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match "http\.server.*$Port" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

Start-Process python -ArgumentList "-m http.server $Port --directory `"$OutputDir`"" -WindowStyle Minimized
Start-Sleep -Seconds 1
Start-Process msedge.exe "http://127.0.0.1:$Port/designs/oracle_catalog_preview.html?v=$v"