[CmdletBinding()]
param(
    [string]$Order = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$TalentRoot   = "C:\Users\toome\Desktop\SovereignCore"
$LaunchDir    = Join-Path $TalentRoot "Talent_Launch_2026"
$LiveDir      = Join-Path $LaunchDir "02_LIVE_CAMERA_HEADSHOTS"
$LauncherPath = Join-Path $TalentRoot "Launch-TalentProduction.ps1"

$Files = @(Get-ChildItem -Path $LiveDir -File | Where-Object { $_.Extension.ToLower() -in @(".jpg", ".jpeg", ".png") } | Sort-Object Name)
if ($Files.Count -eq 0) {
    throw "No headshots found in $LiveDir."
}

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " QUEUED AGENCY HEADSHOT ORDER (First 2 attach to CESD & TAKE 3)" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
for ($i = 0; $i -lt $Files.Count; $i++) {
    $slot = if ($i -lt 2) { "[ATTACHED #$($i+1)]" } else { "[BACKUP   #$($i+1)]" }
    Write-Host ("  {0}) {1} {2} ({3} KB)" -f ($i + 1), $slot, $Files[$i].Name, [math]::Round($Files[$i].Length / 1KB, 1)) -ForegroundColor White
}

if ([string]::IsNullOrWhiteSpace($Order)) {
    Write-Host ""
    Write-Host "Enter new priority order separated by commas (example: 2,1,3 or 3,1,2) or press Enter to cancel:" -ForegroundColor Yellow
    $Order = Read-Host "New Order"
}
if ([string]::IsNullOrWhiteSpace($Order)) {
    Write-Host "[CANCELLED] Order unchanged." -ForegroundColor DarkGray
    exit 0
}

$Picks = @($Order -split '[,\s]+' | Where-Object { $_ -match '^\d+$' } | ForEach-Object { [int]$_ })
$Ordered = [System.Collections.Generic.List[System.IO.FileInfo]]::new()
$Used = [System.Collections.Generic.HashSet[int]]::new()

foreach ($num in $Picks) {
    $idx = $num - 1
    if ($idx -ge 0 -and $idx -lt $Files.Count -and $Used.Add($idx)) {
        $Ordered.Add($Files[$idx])
    }
}
for ($i = 0; $i -lt $Files.Count; $i++) {
    if ($Used.Add($i)) { $Ordered.Add($Files[$i]) }
}

# Pass 1: Temporary names to avoid collisions
$TempList = @()
for ($i = 0; $i -lt $Ordered.Count; $i++) {
    $f = $Ordered[$i]
    $tmpName = "__tmp_swap_{0:D2}_{1}" -f ($i + 1), $f.Name
    Rename-Item -Path $f.FullName -NewName $tmpName
    $TempList += [PSCustomObject]@{ TempPath = (Join-Path $LiveDir $tmpName); OrigName = $f.Name }
}

# Pass 2: Clean 01_, 02_, 03_ priority prefixes
for ($i = 0; $i -lt $TempList.Count; $i++) {
    $cleanBase = $TempList[$i].OrigName -replace '^(\d{2}_)+', ''
    $finalName = "{0:D2}_{1}" -f ($i + 1), $cleanBase
    Rename-Item -Path $TempList[$i].TempPath -NewName $finalName
    Write-Host ("  [SET #{0}] -> {1}" -f ($i + 1), $finalName) -ForegroundColor Green
}

Write-Host "[RESTAGE] Rebuilding CESD & TAKE 3 drafts + refreshing Dashboard..." -ForegroundColor Cyan
& powershell.exe -ExecutionPolicy Bypass -File $LauncherPath -Mode Stage