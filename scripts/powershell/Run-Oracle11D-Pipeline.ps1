[CmdletBinding()]
param(
    [string]$OutputDir = "C:\OracleSystems\Catalog",
    [int]$Port = 8766,
    [switch]$InstallBlender,
    [switch]$NoBrowser
)
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$AssetsDir = Join-Path $OutputDir "assets"
$DesignsDir = Join-Path $OutputDir "designs"
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$LogPath = Join-Path $OutputDir "logs\pipeline_$Stamp.log"

function Log([string]$Msg, [string]$Color = "Gray") {
    $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $Msg
    Add-Content -Path $LogPath -Value $line -Encoding ASCII
    Write-Host $line -ForegroundColor $Color
}

$Skus = @(
    @{ SKU="CDX-001"; Title="CDX-001 | Codex Drop [S.T.F.U.A.M.Y.O.F.B.]"; Price="28.00"; Badge="CAP 144"; Motif="Obsidian, cyan & bronze 4D manifold" }
    @{ SKU="CDX-002"; Title="CDX-002 | Codex Drop [W.I.T.A.F.I.W.W.P.]"; Price="29.00"; Badge="CAP 233"; Motif="Folded spatial boundary warp" }
    @{ SKU="CDX-003"; Title="CDX-003 | Codex Drop [D.F.W.M.A.I.W.F.W.Y.]"; Price="31.00"; Badge="CAP 377"; Motif="Silent geometry into living signal" }
    @{ SKU="CDX-004"; Title="CDX-004 | Codex Drop [T.M.C.H.B.A.F.E.]"; Price="34.00"; Badge="CAP 610"; Motif="Time-wave hyper-ribbon" }
    @{ SKU="CDX-005"; Title="CDX-005 | Codex Drop [I.J.W.T.G.T.F.H.]"; Price="39.00"; Badge="CAP 987"; Motif="Edge inversion lattice" }
    @{ SKU="CDX-006"; Title="CDX-006 | Codex Drop [I.D.K.W.T.F.I.D.]"; Price="47.00"; Badge="CAP 1597"; Motif="Observer singularity vortex" }
    @{ SKU="OS-TR-001"; Title="OS-TR-001 | 3-Card Quantum Alignment Reading"; Price="35.00"; Badge="3-CARD"; Motif="Three obsidian & bronze tarot frames" }
    @{ SKU="OS-TR-002"; Title="OS-TR-002 | Celtic Cross Matrix Reading"; Price="85.00"; Badge="10-CARD"; Motif="Celtic Cross over cyan tesseract grid" }
    @{ SKU="OS-TR-003"; Title="OS-TR-003 | Monthly Collective Frequency Pass"; Price="19.99"; Badge="MONTHLY"; Motif="Lunar dial with cyan sine waves" }
    @{ SKU="OS-TR-AURA"; Title="OS-TR-AURA | 4K Aura & Tarot Render"; Price="49.00"; Badge="4K AURA"; Motif="Entropy sacred geometry render" }
    @{ SKU="OS-DG-001"; Title="OS-DG-001 | Quantum Meditation & Focus Pack"; Price="24.00"; Badge="AUDIO+PDF"; Motif="Mobius strip HUD" }
    @{ SKU="OS-DG-002"; Title="OS-DG-002 | 4D/5D Wallpaper & Overlay Vault"; Price="18.00"; Badge="25 ASSETS"; Motif="Prime-Fibonacci hyperspiral" }
    @{ SKU="OS-DG-003"; Title="OS-DG-003 | Tarot Archetype Field Manual"; Price="29.00"; Badge="MANUAL"; Motif="Bronze compass rose on obsidian" }
    @{ SKU="ORACLE-4K-11D"; Title="ORACLE-4K-11D | Commercial Studio Visual Suite"; Price="499.00"; Badge="STUDIO 4K"; Motif="Anamorphic 11D manifold" }
    @{ SKU="ORACLE-4K-11D-PRO"; Title="ORACLE-4K-11D-PRO | Turnkey Creator & 1-of-1 Stack"; Price="1500.00"; Badge="1-OF-1"; Motif="Multi-layer shader rig" }
    @{ SKU="OS-MR-001"; Title="OS-MR-001 | Tesseract Pullover Hoodie"; Price="58.00"; Badge="HOODIE"; Motif="320gsm black fleece tesseract" }
    @{ SKU="OS-MR-002"; Title="OS-MR-002 | Mobius Frequency 15oz Mug"; Price="22.00"; Badge="15OZ MUG"; Motif="Bronze & cyan Mobius wrap" }
    @{ SKU="OS-MR-003"; Title="OS-MR-003 | Prime-Fibonacci XL Desk Mat"; Price="39.00"; Badge="900X400"; Motif="Golden-ratio coordinate spiral" }
    @{ SKU="OS-MR-004"; Title="OS-MR-004 | Metallic Sigil Sticker Pack"; Price="14.00"; Badge="6-PACK"; Motif="Six die-cut metallic sigils" }
    @{ SKU="OS-WEB-897"; Title="OS-WEB-897 | Interactive Web Calculator Build"; Price="897.00"; Badge="FIXED"; Motif="Minimal terminal HUD readout" }
    @{ SKU="OS-SC-DEP"; Title="OS-SC-DEP | SovereignCore / M.O.N.D.A.Y. Deposit"; Price="2500.00"; Badge="15K+/60K+"; Motif="Telemetry ring (15K+/60K+)" }
    @{ SKU="OS-PN-DEP"; Title="OS-PN-DEP | Dedicated Pro_Node Hardware Deposit"; Price="10000.00"; Badge="PRO_NODE"; Motif="Obsidian rack (USD 49,999)" }
)

$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pyCmd) { throw "Python not found on PATH. Install Python 3.11+ or add it to PATH." }

if ($InstallBlender -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    Log "Installing Blender via winget..." "Cyan"
    winget install --id BlenderFoundation.Blender -e --accept-source-agreements --accept-package-agreements | Out-Null
}

Log "Ensuring numpy & pillow are installed..." "Cyan"
& $pyCmd.Source -m pip install --quiet --upgrade numpy pillow

$pyRender = Join-Path $env:TEMP "oracle_11d_render.py"
@"
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out_dir = sys.argv[1]
skus = sys.argv[2:]
W, H = 960, 640

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
nx = (xx - W * 0.5) / (W * 0.5)
ny = (yy - H * 0.5) / (H * 0.5)
r = np.sqrt(nx*nx + ny*ny) + 1e-5
theta = np.arctan2(ny, nx)

obsidian = np.array([7.0, 10.0, 16.0], dtype=np.float32)
cyan     = np.array([64.0, 218.0, 255.0], dtype=np.float32)
bronze   = np.array([172.0, 136.0, 96.0], dtype=np.float32)
pewter   = np.array([92.0, 114.0, 146.0], dtype=np.float32)

for idx, sku in enumerate(skus):
    seed = (idx + 1) * 1.61803398875
    mode = idx % 4

    if mode == 0:
        # Codex / 11D folded manifold
        warp = r + 0.16 * np.sin(theta * 4.0 + seed) * np.exp(-r * 1.1)
        ridges = np.abs(np.sin(warp * 17.0 + seed)) ** 7.0
        caustics = np.abs(np.cos(theta * 5.0 - np.log(r + 0.2) * 8.0 + seed)) ** 9.0
        field = np.clip(ridges * 0.9 + caustics * 0.55, 0.0, 1.3)
    elif mode == 1:
        # Tarot / Aura radial harmonic rings
        rings = np.exp(-((np.sin(r * 14.0 + seed)) ** 2) / 0.025)
        rays = (0.5 + 0.5 * np.cos(theta * 12.0 + seed * 2.0)) ** 3.0
        field = np.clip(rings * 0.75 + rays * 0.45, 0.0, 1.2)
    elif mode == 2:
        # Spiral / Mobius wave interference
        spiral = np.abs(np.sin(theta * 2.0 - r * 12.0 + seed)) ** 5.0
        wave = np.exp(-((ny + 0.22 * np.sin(nx * 5.0 + seed)) ** 2) / 0.04)
        field = np.clip(spiral * 0.7 + wave * 0.85, 0.0, 1.3)
    else:
        # Enterprise / HUD lattice glow
        grid = (np.abs(np.sin(nx * 14.0 + seed)) ** 18.0) + (np.abs(np.sin(ny * 14.0 + seed)) ** 18.0)
        core = np.exp(-(r ** 2) / 0.18)
        field = np.clip(grid * 0.65 + core * 0.95, 0.0, 1.3)

    lobe_c = np.exp(-((nx + 0.32*math.cos(seed))**2 + (ny + 0.20*math.sin(seed))**2) / 0.22)
    lobe_b = np.exp(-((nx - 0.34*math.sin(seed))**2 + (ny - 0.24*math.cos(seed))**2) / 0.24)

    rgb = obsidian[None, None, :]
    rgb += pewter[None, None, :] * (field * 0.35)[..., None]
    rgb += cyan[None, None, :]   * np.clip(field * 0.85 + lobe_c * 0.65, 0.0, 1.3)[..., None]
    rgb += bronze[None, None, :] * np.clip(lobe_b * 0.95 + (field * 0.35), 0.0, 1.2)[..., None]

    # AgX-inspired shoulder rolloff (zero yellow/green blowout)
    rgb = 255.0 * (1.0 - np.exp(-np.clip(rgb, 0.0, 320.0) / 165.0))
    vig = np.clip(1.15 - 0.58 * (r ** 1.6), 0.15, 1.0)[..., None]
    img = Image.fromarray((rgb * vig).astype(np.uint8), mode="RGB")

    # Soft bloom pass + subtle scanline/frame polish
    glow = img.filter(ImageFilter.GaussianBlur(radius=9.0))
    img = Image.blend(img, glow, 0.28)
    draw = ImageDraw.Draw(img)
    draw.rectangle([14, 14, W-14, H-14], outline=(48, 66, 92), width=2)
    img.save(os.path.join(out_dir, f"{sku}.png"), optimize=True)

print("RENDERED_22_OK")
"@ | Set-Content $pyRender -Encoding ASCII

Log "Rendering 22 SKU 11D assets..." "Cyan"
& $pyCmd.Source $pyRender $AssetsDir ($Skus | ForEach-Object { $_.SKU }) | Tee-Object -FilePath $LogPath -Append

$v = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$cards = foreach ($s in $Skus) {
    "<article style='background:#121622;border:1px solid #263046;border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:8px'>" +
    "<img src='../assets/$($s.SKU).png?v=$v' alt='$($s.SKU)' style='width:100%;height:200px;object-fit:cover;border-radius:8px;background:#090C12'>" +
    "<div style='color:#40DAFF;font-size:12px;letter-spacing:0.06em'>$($s.SKU) &bull; $($s.Badge)</div>" +
    "<h3 style='margin:0;color:#F1F5F9;font-size:15px'>$($s.Title)</h3>" +
    "<div style='color:#94A3B8;font-size:12px'>$($s.Motif)</div>" +
    "<div style='margin-top:auto;color:#AC8860;font-weight:700;font-size:14px'>USD $($s.Price)</div></article>"
}
$html = "<!doctype html><html><head><meta charset='utf-8'><title>Oracle Systems Catalog</title></head>" +
        "<body style='margin:0;background:#070A10;color:#E2E8F0;font-family:Segoe UI,system-ui,sans-serif;padding:24px'>" +
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:18px'>" +
        "<h1 style='margin:0;color:#AC8860;font-size:22px;letter-spacing:0.05em'>ORACLE SYSTEMS // 22-SKU 11D CATALOG</h1>" +
        "<span style='color:#64748B;font-size:12px'>Build v=$v</span></div>" +
        "<main style='display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:16px'>$($cards -join "`n")</main></body></html>"

$htmlPath = Join-Path $DesignsDir "oracle_catalog_preview.html"
[System.IO.File]::WriteAllText($htmlPath, $html, (New-Object System.Text.UTF8Encoding($true)))
Log "Wrote preview -> $htmlPath" "Green"

# Stop old local http.server instances on this folder/port before starting fresh
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='python3.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match "http\.server.*$Port" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

Start-Process -FilePath $pyCmd.Source -ArgumentList "-m http.server $Port --directory `"$OutputDir`"" -WindowStyle Minimized
Start-Sleep -Seconds 1

if (-not $NoBrowser) {
    Start-Process msedge.exe "http://127.0.0.1:$Port/designs/oracle_catalog_preview.html?v=$v"
}