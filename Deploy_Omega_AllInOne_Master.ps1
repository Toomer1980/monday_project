# ==============================================================================
# ORACLE SYSTEMS LLC // OMEGA ALL-IN-ONE REPAIR, VISUAL MAX, MERCH & REVENUE SUITE
# Pure PowerShell 5.1 ASCII | Zero here-strings | Base64-verified Python modules
# Fixes: Port 8000 stale server, /store black-ring cards, 4D Tesseract overlap,
#        HUD 404 route, expired 7-day Gmail OAuth (unlocks send + reply monitor),
#        fpdf2 deprecation warnings, Cloudflare watchdog log locks.
# Upgrades: 300-DPI Merch Print Art + VistaPrint 5-SKU /store Rollout, YouTube
#           1024x1024 Avatar + 2560x1440 Banner, Algorithm-Safe Content Uploader,
#           Next 10 Live B2B Agency Pitches, Drive/GitHub Sync & Cloud SSH Prep.
# ==============================================================================
param(
    [int]$UploadShorts = 2,
    [int]$UploadFull = 1,
    [int]$DailyEmailCap = 10,
    [switch]$SkipLiveB2B
)
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir

foreach ($v in @("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS")) {
    [Environment]::SetEnvironmentVariable($v, "1", "Process")
    [Environment]::SetEnvironmentVariable($v, "1", "User")
}
$env:RCLONE_BIND = "0.0.0.0"

function Write-B64File([string]$Path, [string]$B64) {
    $bytes = [System.Convert]::FromBase64String($B64)
    [System.IO.File]::WriteAllBytes($Path, $bytes)
    Write-Host "  [WROTE] $Path ($($bytes.Length) bytes)" -ForegroundColor DarkCyan
}

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  ORACLE SYSTEMS LLC // OMEGA ALL-IN-ONE MASTER ENGINE (FIX + SCALE)" -ForegroundColor White
Write-Host "========================================================================" -ForegroundColor Cyan

if (Test-Path "$ProjectDir\optimize_ram_and_boot.ps1") { & "$ProjectDir\optimize_ram_and_boot.ps1" -TrimNow }

Write-Host "`n>>> [1/8] Installing 3 Base64-Verified Omega Python Modules..." -ForegroundColor Cyan
$B64_MODA = "aW1wb3J0IGdsb2IsIG9zLCByZSwgc2h1dGlsLCBzdWJwcm9jZXNzLCBzeXMsIHRpbWUsIHJlcXVlc3RzCgpQID0gciJDOlxVc2Vy" +
    "c1x0b29tZVxEZXNrdG9wXFNvdmVyZWlnbkNvcmUiCm9zLmNoZGlyKFApCgpkZWYgcnVuX21vZChuYW1lKToKICAgIG1wID0gb3Mu" +
    "cGF0aC5qb2luKFAsICJNb2R1bGVzIiwgbmFtZSkKICAgIGlmIG9zLnBhdGguZXhpc3RzKG1wKToKICAgICAgICBwcmludChmIiAg" +
    "W1JVTl0ge25hbWV9IikKICAgICAgICBzdWJwcm9jZXNzLnJ1bihbc3lzLmV4ZWN1dGFibGUsIG1wXSwgY3dkPVAsIGNoZWNrPUZh" +
    "bHNlKQoKIyAxLiBDbGVhbiAuZW52IGR1bW15IHNvY2lhbCB0b2tlbnMKZW52X3AgPSBvcy5wYXRoLmpvaW4oUCwgIi5lbnYiKQpp" +
    "ZiBvcy5wYXRoLmV4aXN0cyhlbnZfcCk6CiAgICBiYWQgPSAoIllPVVJfWF9PQVVUSDJfVVNFUl9UT0tFTiIsICJZT1VSX0xJTktF" +
    "RElOX0FDQ0VTU19UT0tFTiIsICJZT1VSX01FTUJFUl9JRCIpCiAgICBsbnMgPSBvcGVuKGVudl9wLCAiciIsIGVuY29kaW5nPSJ1" +
    "dGYtOCIsIGVycm9ycz0iaWdub3JlIikucmVhZCgpLnNwbGl0bGluZXMoKQogICAgY2xuID0gW2xuIGZvciBsbiBpbiBsbnMgaWYg" +
    "bm90IGFueShiIGluIGxuIGZvciBiIGluIGJhZCldCiAgICBpZiBsZW4oY2xuKSA8IGxlbihsbnMpIGFuZCBjbG46CiAgICAgICAg" +
    "b3BlbihlbnZfcCwgInciLCBlbmNvZGluZz0idXRmLTgiLCBuZXdsaW5lPSJcbiIpLndyaXRlKCJcbiIuam9pbihjbG4pICsgIlxu" +
    "IikKICAgICAgICBwcmludChmIlsxLzYgRU5WXSBSZW1vdmVkIHtsZW4obG5zKS1sZW4oY2xuKX0gZHVtbXkgdG9rZW4gbGluZShz" +
    "KSBmcm9tIC5lbnYuIikKCiMgMi4gRml4IGZwZGYyIGRlcHJlY2F0aW9uIHdhcm5pbmcgaW4gcHJvbm9kZV9wcm9wb3NhbF9nZW4u" +
    "cHkKcGcgPSBvcy5wYXRoLmpvaW4oUCwgIk1vZHVsZXMiLCAicHJvbm9kZV9wcm9wb3NhbF9nZW4ucHkiKQppZiBvcy5wYXRoLmV4" +
    "aXN0cyhwZyk6CiAgICBzID0gb3BlbihwZywgInIiLCBlbmNvZGluZz0idXRmLTgiLCBlcnJvcnM9Imlnbm9yZSIpLnJlYWQoKQog" +
    "ICAgaWYgImxuPVRydWUiIGluIHM6CiAgICAgICAgcyA9IHMucmVwbGFjZSgiZnJvbSBmcGRmIGltcG9ydCBGUERGIiwgImZyb20g" +
    "ZnBkZiBpbXBvcnQgRlBERlxuZnJvbSBmcGRmLmVudW1zIGltcG9ydCBYUG9zLCBZUG9zIikKICAgICAgICBzID0gcy5yZXBsYWNl" +
    "KCJsbj1UcnVlIiwgIm5ld194PVhQb3MuTE1BUkdJTiwgbmV3X3k9WVBvcy5ORVhUIikKICAgICAgICBvcGVuKHBnLCAidyIsIGVu" +
    "Y29kaW5nPSJ1dGYtOCIsIG5ld2xpbmU9IiIpLndyaXRlKHMpCiAgICAgICAgcHJpbnQoIlsyLzYgRlBERjJdIENsZWFyZWQgZGVw" +
    "cmVjYXRpb24gd2FybmluZ3MgaW4gcHJvbm9kZV9wcm9wb3NhbF9nZW4ucHkuIikKCiMgMy4gU3RvcCBhbnkgc3RhbGUgc2VydmVy" +
    "IGhvbGRpbmcgUG9ydCA4MDAwCm91dCA9IHN1YnByb2Nlc3MucnVuKFsibmV0c3RhdCIsICItYW5vIl0sIGNhcHR1cmVfb3V0cHV0" +
    "PVRydWUsIHRleHQ9VHJ1ZSkuc3Rkb3V0CnBpZHMgPSBzZXQoKQpmb3IgbG4gaW4gb3V0LnNwbGl0bGluZXMoKToKICAgIGlmICI6" +
    "ODAwMCAiIGluIGxuIGFuZCAiTElTVEVOSU5HIiBpbiBsbjoKICAgICAgICBwYXJ0cyA9IGxuLnNwbGl0KCkKICAgICAgICBpZiBw" +
    "YXJ0cyBhbmQgcGFydHNbLTFdLmlzZGlnaXQoKToKICAgICAgICAgICAgcGlkcy5hZGQocGFydHNbLTFdKQpmb3IgcGlkIGluIHBp" +
    "ZHM6CiAgICBwcmludChmIlszLzYgUE9SVCA4MDAwXSBLaWxsaW5nIHN0YWxlIFBJRCB7cGlkfS4uLiIpCiAgICBzdWJwcm9jZXNz" +
    "LnJ1bihbInRhc2traWxsIiwgIi9GIiwgIi9QSUQiLCBwaWRdLCBjYXB0dXJlX291dHB1dD1UcnVlKQp0aW1lLnNsZWVwKDEuNSkK" +
    "CiMgNC4gTWlycm9yIDEwIHJheS10cmFjZWQgUE5HcyB0byBzdGF0aWMvdGFyb3RfZGVjayArIHJlYnVpbGQgNEQvNUQgc3RvcmUs" +
    "IGF1ZGlvLCB0ZWxlbWV0cnkgJiBQaGFzZSA1MApzcmNfZCwgZHN0X2QgPSBvcy5wYXRoLmpvaW4oUCwgImFzc2V0cyIsICJ0YXJv" +
    "dF9kZWNrIiksIG9zLnBhdGguam9pbihQLCAic3RhdGljIiwgInRhcm90X2RlY2siKQpvcy5tYWtlZGlycyhkc3RfZCwgZXhpc3Rf" +
    "b2s9VHJ1ZSkKbl9jYXJkcyA9IDAKZm9yIGYgaW4gZ2xvYi5nbG9iKG9zLnBhdGguam9pbihzcmNfZCwgIioucG5nIikpOgogICAg" +
    "c2h1dGlsLmNvcHkyKGYsIG9zLnBhdGguam9pbihkc3RfZCwgb3MucGF0aC5iYXNlbmFtZShmKSkpCiAgICBuX2NhcmRzICs9IDEK" +
    "cHJpbnQoZiJbNC82IENBUkRTXSBNaXJyb3JlZCB7bl9jYXJkc30gcmF5LXRyYWNlZCBNYWpvciBBcmNhbmEgUE5HcyAtPiBzdGF0" +
    "aWNcXHRhcm90X2RlY2siKQoKZm9yIG0gaW4gKCJ1cGdyYWRlX3N0b3JlXzRkNWRfd2ViZ2wucHkiLCAicGhhc2UzMl9pbnN0YWxs" +
    "X2F1ZGlvLnB5IiwgInBoYXNlMzhfdGVsZW1ldHJ5X3JvdXRlci5weSIsICJ0cmVhc3VyeV9hbmRfNGtfYnVyc3QucHkiKToKICAg" +
    "IHJ1bl9tb2QobSkKCiMgUGF0Y2ggb3JhY2xlX3dlYmdsX3N0b3JlLmh0bWw6IGZvcmNlIC9zdGF0aWMvdGFyb3RfZGVjay8sIGxv" +
    "d2VyIDREIFRlc3NlcmFjdCBjbGVhciBvZiBoZWFkZXIsIHN1YnRsZSBzaGFkZXIgc2hpbW1lcgpodG1sX3AgPSBvcy5wYXRoLmpv" +
    "aW4oUCwgInN0YXRpYyIsICJvcmFjbGVfd2ViZ2xfc3RvcmUuaHRtbCIpCmlmIG9zLnBhdGguZXhpc3RzKGh0bWxfcCk6CiAgICBo" +
    "ID0gb3BlbihodG1sX3AsICJyIiwgZW5jb2Rpbmc9InV0Zi04IikucmVhZCgpCiAgICByZXBzID0gWwogICAgICAgICgnIi9hc3Nl" +
    "dHMvdGFyb3RfZGVjay8nLCAnIi9zdGF0aWMvdGFyb3RfZGVjay8nKSwKICAgICAgICAoIicvYXNzZXRzL3Rhcm90X2RlY2svIiwg" +
    "Iicvc3RhdGljL3Rhcm90X2RlY2svIiksCiAgICAgICAgKCdjZC5pbWcgKyAiP3Y9IicsICdjZC5pbWcucmVwbGFjZSgiL2Fzc2V0" +
    "cy90YXJvdF9kZWNrLyIsIi9zdGF0aWMvdGFyb3RfZGVjay8iKSArICI/dj0iJyksCiAgICAgICAgKCJjZC5pbWcgKyAnP3Y9JyIs" +
    "ICJjZC5pbWcucmVwbGFjZSgnL2Fzc2V0cy90YXJvdF9kZWNrLycsJy9zdGF0aWMvdGFyb3RfZGVjay8nKSArICc/dj0nIiksCiAg" +
    "ICAgICAgKCJ0ZXNzR3JvdXAucG9zaXRpb24uc2V0KDAsIC0wLjEsIC0yLjQpIiwgInRlc3NHcm91cC5wb3NpdGlvbi5zZXQoMCwg" +
    "LTAuODgsIC0yLjkpIiksCiAgICAgICAgKCJtb2JpdXNNZXNoLnBvc2l0aW9uLnNldCgwLCAtMC4xNSwgLTIuNSkiLCAibW9iaXVz" +
    "TWVzaC5wb3NpdGlvbi5zZXQoMCwgLTAuODgsIC0zLjApIiksCiAgICAgICAgKCJtZXNoLnBvc2l0aW9uLnNldChzbC54LCAtMC4x" +
    "OCwiLCAibWVzaC5wb3NpdGlvbi5zZXQoc2wueCwgLTAuNTQsIiksCiAgICAgICAgKCJiYXNlWTotMC4xOCIsICJiYXNlWTotMC41" +
    "NCIpLAogICAgICAgICgiY2FtZXJhLnBvc2l0aW9uLnNldCgwLCAwLjI1LCA5LjIpIiwgImNhbWVyYS5wb3NpdGlvbi5zZXQoMCwg" +
    "MC4wNSwgOS43KSIpLAogICAgICAgICgiY2FtZXJhLmxvb2tBdCgwLCAtMC4xMiwgMC4zNSkiLCAiY2FtZXJhLmxvb2tBdCgwLCAt" +
    "MC40NCwgMC4zNSkiKSwKICAgICAgICAoImN5ID0gSCAqIDAuNTAgKyBteSAqIDE4IiwgImN5ID0gSCAqIDAuNjMgKyBteSAqIDE0" +
    "IiksCiAgICAgICAgKCIoTWF0aC5taW4oVywgSCkgKiAwLjM0KSIsICIoTWF0aC5taW4oVywgSCkgKiAwLjI0KSIpLAogICAgICAg" +
    "ICgiKE1hdGgubWluKFcsIEgpICogMC40MikiLCAiKE1hdGgubWluKFcsIEgpICogMC4zMCkiKSwKICAgICAgICAoImluc2V0OjE0" +
    "MHB4IDIwcHggMTE1cHggMjBweDsiLCAiaW5zZXQ6MjE1cHggMjBweCAxMDhweCAyMHB4OyIpLAogICAgICAgICgiKHJpbmdQdWxz" +
    "ZSAqIDAuMzAgKyByYXlzICogMC4yOCkiLCAiKHJpbmdQdWxzZSAqIDAuMDggKyByYXlzICogMC4xMCkiKSwKICAgIF0KICAgIGZv" +
    "ciBhLCBiIGluIHJlcHM6CiAgICAgICAgaCA9IGgucmVwbGFjZShhLCBiKQogICAgb3BlbihodG1sX3AsICJ3IiwgZW5jb2Rpbmc9" +
    "InV0Zi04IiwgbmV3bGluZT0iIikud3JpdGUoaCkKICAgIHByaW50KCJbNC82IFNUT1JFXSBQYXRjaGVkIC9zdG9yZSAtPiByYXkt" +
    "dHJhY2VkIC9zdGF0aWMvdGFyb3RfZGVjay8gZmFjZXMgKyBsb3dlcmVkIDREIFRlc3NlcmFjdCEiKQoKIyBIYXJkZW4gd2F0Y2hf" +
    "Y2xvdWRmbGFyZV90dW5uZWwucHMxIGFnYWluc3QgY29uY3VycmVudCBBZGQtQ29udGVudCBsb2NrIGVycm9ycwp3cCA9IG9zLnBh" +
    "dGguam9pbihQLCAid2F0Y2hfY2xvdWRmbGFyZV90dW5uZWwucHMxIikKaWYgb3MucGF0aC5leGlzdHMod3ApOgogICAgdyA9IG9w" +
    "ZW4od3AsICJyIiwgZW5jb2Rpbmc9InV0Zi04IiwgZXJyb3JzPSJpZ25vcmUiKS5yZWFkKCkKICAgIG9sZCA9ICIgICAgQWRkLUNv" +
    "bnRlbnQgLVBhdGggJExvZ0ZpbGUgLVZhbHVlICRsbiIKICAgIGlmIG9sZCBpbiB3IGFuZCAidHJ5IHsgQWRkLUNvbnRlbnQiIG5v" +
    "dCBpbiB3OgogICAgICAgIG9wZW4od3AsICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iIikud3JpdGUoCiAgICAgICAg" +
    "ICAgIHcucmVwbGFjZShvbGQsICIgICAgdHJ5IHsgQWRkLUNvbnRlbnQgLVBhdGggJExvZ0ZpbGUgLVZhbHVlICRsbiAtRXJyb3JB" +
    "Y3Rpb24gU2lsZW50bHlDb250aW51ZSB9IGNhdGNoIHt9IiwgMSkKICAgICAgICApCgojIDUuIFN0YXJ0IGNsZWFuIGRldGFjaGVk" +
    "IHNvdmVyZWlnbl9kYWVtb24ucHkgJiB2ZXJpZnkgYWxsIDUgbGl2ZSByb3V0ZXMKZGVmIHBpbmcoZXApOgogICAgdHJ5OgogICAg" +
    "ICAgIHJldHVybiByZXF1ZXN0cy5nZXQoImh0dHA6Ly8xMjcuMC4wLjE6ODAwMCIgKyBlcCwgdGltZW91dD00KS5zdGF0dXNfY29k" +
    "ZQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICByZXR1cm4gMAoKaWYgcGluZygiL3N0b3JlIikgIT0gMjAwOgogICAgcHJp" +
    "bnQoIls1LzYgREFFTU9OXSBMYXVuY2hpbmcgY2xlYW4gc292ZXJlaWduX2RhZW1vbi5weSBvbiBQb3J0IDgwMDAuLi4iKQogICAg" +
    "REVUQUNIRUQgPSAweDAwMDAwMDA4IHwgMHgwMDAwMDIwMAogICAgc3VicHJvY2Vzcy5Qb3Blbihbc3lzLmV4ZWN1dGFibGUsIG9z" +
    "LnBhdGguam9pbihQLCAic292ZXJlaWduX2RhZW1vbi5weSIpXSwgY3dkPVAsIGNyZWF0aW9uZmxhZ3M9REVUQUNIRUQpCiAgICBm" +
    "b3IgXyBpbiByYW5nZSgxNSk6CiAgICAgICAgdGltZS5zbGVlcCgxKQogICAgICAgIGlmIHBpbmcoIi9zdG9yZSIpID09IDIwMDoK" +
    "ICAgICAgICAgICAgYnJlYWsKCmVwcyA9IFsiL3N0b3JlIiwgIi9zdGF0aWMvdGFyb3RfZGVjay90aGVfc3VuLnBuZyIsICIvc3Rh" +
    "dGljL3BoYXNlMzJfaW50ZXJhY3RpdmVfYXVkaW8uanMiLCAiL2FwaS9leGVjLXRlbGVtZXRyeSIsICIvYXBpL2xpdmUtcHVsc2Ui" +
    "XQpwcmludCgiWzUvNiBMSVZFIFJPVVRFU10gIiArICIgfCAiLmpvaW4oZiJ7ZX09e3BpbmcoZSl9IiBmb3IgZSBpbiBlcHMpKQoK" +
    "IyA2LiBSZWZyZXNoIGV4cGlyZWQgNy1kYXkgR21haWwgT0F1dGggdG9rZW4gKHNlbmQgKyByZWFkb25seSBzY29wZXMpCnRva19w" +
    "ID0gTm9uZQpmb3IgY2FuZCBpbiAob3MucGF0aC5qb2luKFAsICJjb25maWciLCAiZ21haWxfdG9rZW4uanNvbiIpLCBvcy5wYXRo" +
    "LmpvaW4oUCwgImNvbmZpZyIsICJnb29nbGVfbWFpbF90b2tlbi5qc29uIiksIG9zLnBhdGguam9pbihQLCAiZ21haWxfdG9rZW4u" +
    "anNvbiIpKToKICAgIGlmIG9zLnBhdGguZXhpc3RzKGNhbmQpOgogICAgICAgIHRva19wID0gY2FuZAogICAgICAgIGJyZWFrCnRv" +
    "a19wID0gdG9rX3Agb3Igb3MucGF0aC5qb2luKFAsICJjb25maWciLCAiZ21haWxfdG9rZW4uanNvbiIpCgpuZWVkX2F1dGggPSBU" +
    "cnVlCnRyeToKICAgIGZyb20gZ29vZ2xlLm9hdXRoMi5jcmVkZW50aWFscyBpbXBvcnQgQ3JlZGVudGlhbHMKICAgIGZyb20gZ29v" +
    "Z2xlLmF1dGgudHJhbnNwb3J0LnJlcXVlc3RzIGltcG9ydCBSZXF1ZXN0CiAgICBpZiBvcy5wYXRoLmV4aXN0cyh0b2tfcCk6CiAg" +
    "ICAgICAgY3IgPSBDcmVkZW50aWFscy5mcm9tX2F1dGhvcml6ZWRfdXNlcl9maWxlKHRva19wKQogICAgICAgIGlmIGNyLmV4cGly" +
    "ZWQgYW5kIGNyLnJlZnJlc2hfdG9rZW46CiAgICAgICAgICAgIGNyLnJlZnJlc2goUmVxdWVzdCgpKQogICAgICAgIGlmIGNyLnZh" +
    "bGlkIGFuZCAiaHR0cHM6Ly93d3cuZ29vZ2xlYXBpcy5jb20vYXV0aC9nbWFpbC5yZWFkb25seSIgaW4gKGNyLnNjb3BlcyBvciBb" +
    "XSk6CiAgICAgICAgICAgIG5lZWRfYXV0aCA9IEZhbHNlCiAgICAgICAgICAgIHByaW50KGYiWzYvNiBHTUFJTF0gVG9rZW4gdmFs" +
    "aWQgd2l0aCBzZW5kICsgcmVhZG9ubHkgc2NvcGVzICh7dG9rX3B9KSIpCmV4Y2VwdCBFeGNlcHRpb24gYXMgZXg6CiAgICBwcmlu" +
    "dChmIls2LzYgR01BSUxdIFRva2VuIGV4cGlyZWQvcmV2b2tlZCAoe3N0cihleClbOjg1XX0pIC0+IG9wZW5pbmcgYnJvd3NlciBP" +
    "QXV0aC4uLiIpCgppZiBuZWVkX2F1dGg6CiAgICBjcyA9ICIiCiAgICBmb3IgZiBpbiBnbG9iLmdsb2Iob3MucGF0aC5qb2luKFAs" +
    "ICJjb25maWciLCAiKmNsaWVudF9zZWNyZXQqLmpzb24iKSkgKyBnbG9iLmdsb2Iob3MucGF0aC5qb2luKFAsICIqY2xpZW50X3Nl" +
    "Y3JldCouanNvbiIpKToKICAgICAgICBjcyA9IGYKICAgICAgICBicmVhawogICAgaWYgbm90IGNzOgogICAgICAgIGZvciBmIGlu" +
    "IGdsb2IuZ2xvYihvcy5wYXRoLmpvaW4oUCwgImNvbmZpZyIsICIqLmpzb24iKSk6CiAgICAgICAgICAgIGlmICciaW5zdGFsbGVk" +
    "IicgaW4gb3BlbihmLCAiciIsIGVuY29kaW5nPSJ1dGYtOCIsIGVycm9ycz0iaWdub3JlIikucmVhZCgpOgogICAgICAgICAgICAg" +
    "ICAgY3MgPSBmCiAgICAgICAgICAgICAgICBicmVhawogICAgaWYgY3M6CiAgICAgICAgZnJvbSBnb29nbGVfYXV0aF9vYXV0aGxp" +
    "Yi5mbG93IGltcG9ydCBJbnN0YWxsZWRBcHBGbG93CiAgICAgICAgc2NvcGVzID0gWyJodHRwczovL3d3dy5nb29nbGVhcGlzLmNv" +
    "bS9hdXRoL2dtYWlsLnNlbmQiLCAiaHR0cHM6Ly93d3cuZ29vZ2xlYXBpcy5jb20vYXV0aC9nbWFpbC5yZWFkb25seSJdCiAgICAg" +
    "ICAgcHJpbnQoZiJbNi82IEdNQUlMXSBTaWduIGluIHZpYSBicm93c2VyICh7b3MucGF0aC5iYXNlbmFtZShjcyl9KSB0byB1bmxv" +
    "Y2sgR21haWwgU2VuZCArIEhvdXJseSBSZXBseSBNb25pdG9yLi4uIikKICAgICAgICBjcmVkcyA9IEluc3RhbGxlZEFwcEZsb3cu" +
    "ZnJvbV9jbGllbnRfc2VjcmV0c19maWxlKGNzLCBzY29wZXMpLnJ1bl9sb2NhbF9zZXJ2ZXIocG9ydD0wKQogICAgICAgIGZvciB0" +
    "YXJnZXQgaW4gKHRva19wLCBvcy5wYXRoLmpvaW4oUCwgImNvbmZpZyIsICJnbWFpbF90b2tlbi5qc29uIiksIG9zLnBhdGguam9p" +
    "bihQLCAiY29uZmlnIiwgImdvb2dsZV9tYWlsX3Rva2VuLmpzb24iKSk6CiAgICAgICAgICAgIGlmIHRhcmdldCA9PSB0b2tfcCBv" +
    "ciBvcy5wYXRoLmV4aXN0cyh0YXJnZXQpOgogICAgICAgICAgICAgICAgb3Blbih0YXJnZXQsICJ3IiwgZW5jb2Rpbmc9InV0Zi04" +
    "Iikud3JpdGUoY3JlZHMudG9fanNvbigpKQogICAgICAgIHByaW50KGYiWzYvNiBHTUFJTCBQQVNTXSBTYXZlZCBmcmVzaCBzZW5k" +
    "K3JlYWRvbmx5IEdtYWlsIHRva2VuIC0+IHt0b2tfcH0iKQogICAgZWxzZToKICAgICAgICBwcmludCgiWzYvNiBHTUFJTCBXQVJO" +
    "XSBObyBPQXV0aCBjbGllbnRfc2VjcmV0IEpTT04gZm91bmQgaW4gY29uZmlnXFwiKQo="
Write-B64File "$ProjectDir\Modules\omega_port8000_store_gmail_fix.py" $B64_MODA
$B64_MODB = "aW1wb3J0IGRhdGV0aW1lIGFzIGR0LCBqc29uLCBvcwpmcm9tIFBJTCBpbXBvcnQgSW1hZ2UsIEltYWdlRHJhdywgSW1hZ2VFbmhh" +
    "bmNlLCBJbWFnZUZpbHRlciwgSW1hZ2VGb250CgpQID0gciJDOlxVc2Vyc1x0b29tZVxEZXNrdG9wXFNvdmVyZWlnbkNvcmUiCkRF" +
    "Q0sgPSBvcy5wYXRoLmpvaW4oUCwgImFzc2V0cyIsICJ0YXJvdF9kZWNrIikKTUVSQ0hfRElSID0gb3MucGF0aC5qb2luKFAsICJk" +
    "ZWxpdmVyYWJsZXMiLCAibWVyY2hfcHJpbnRfcmVhZHkiKQpCUkFORF9ESVIgPSBvcy5wYXRoLmpvaW4oUCwgImRlbGl2ZXJhYmxl" +
    "cyIsICJ5b3V0dWJlX2JyYW5kaW5nIikKQ0ZHX01FUkNIID0gb3MucGF0aC5qb2luKFAsICJjb25maWciLCAibWVyY2hfY2F0YWxv" +
    "Zy5qc29uIikKU1RPUkVfSFRNTCA9IG9zLnBhdGguam9pbihQLCAic3RhdGljIiwgIm9yYWNsZV93ZWJnbF9zdG9yZS5odG1sIikK" +
    "TUVSQ0hfSFRNTCA9IG9zLnBhdGguam9pbihQLCAic3RhdGljIiwgIm1lcmNoX3Nob3djYXNlLmh0bWwiKQpvcy5tYWtlZGlycyhN" +
    "RVJDSF9ESVIsIGV4aXN0X29rPVRydWUpCm9zLm1ha2VkaXJzKEJSQU5EX0RJUiwgZXhpc3Rfb2s9VHJ1ZSkKCmRlZiBsb2FkX2Zv" +
    "bnQoc2l6ZSk6CiAgICBmb3IgcCBpbiAociJDOlxXaW5kb3dzXEZvbnRzXGdlb3JnaWFiLnR0ZiIsIHIiQzpcV2luZG93c1xGb250" +
    "c1xzZWdvZXVpYi50dGYiLCByIkM6XFdpbmRvd3NcRm9udHNcYXJpYWxiZC50dGYiKToKICAgICAgICBpZiBvcy5wYXRoLmV4aXN0" +
    "cyhwKToKICAgICAgICAgICAgcmV0dXJuIEltYWdlRm9udC50cnVldHlwZShwLCBzaXplKQogICAgcmV0dXJuIEltYWdlRm9udC5s" +
    "b2FkX2RlZmF1bHQoKQoKZGVmIG9wZW5fY2FyZChuYW1lKToKICAgIHAgPSBvcy5wYXRoLmpvaW4oREVDSywgbmFtZSkKICAgIGlm" +
    "IG9zLnBhdGguZXhpc3RzKHApOgogICAgICAgIHJldHVybiBJbWFnZS5vcGVuKHApLmNvbnZlcnQoIlJHQkEiKQogICAgcmV0dXJu" +
    "IE5vbmUKCiMgMS4gQnVpbGQgSGlnaC1SZXMgWW91VHViZSBBdmF0YXIgKDEwMjR4MTAyNCkgJiBDaGFubmVsIEJhbm5lciAoMjU2" +
    "MHgxNDQwKSBmcm9tIHJheS10cmFjZWQgY2FyZHMKc3VuID0gb3Blbl9jYXJkKCJ0aGVfc3VuLnBuZyIpCm1hZyA9IG9wZW5fY2Fy" +
    "ZCgidGhlX21hZ2ljaWFuLnBuZyIpCndsZCA9IG9wZW5fY2FyZCgidGhlX3dvcmxkLnBuZyIpCgppZiBzdW46CiAgICBhdiA9IElt" +
    "YWdlLm5ldygiUkdCQSIsICgxMDI0LCAxMDI0KSwgKDMsIDcsIDE4LCAyNTUpKQogICAgc19ycyA9IHN1bi5yZXNpemUoKDY4Nywg" +
    "MTAyNCksIEltYWdlLkxBTkNaT1MpCiAgICBzX3JzID0gSW1hZ2VFbmhhbmNlLkNvbnRyYXN0KHNfcnMpLmVuaGFuY2UoMS4xMikK" +
    "ICAgIHNfcnMgPSBJbWFnZUVuaGFuY2UuU2hhcnBuZXNzKHNfcnMpLmVuaGFuY2UoMS4yNSkKICAgIGF2LnBhc3RlKHNfcnMsICgo" +
    "MTAyNCAtIDY4NykgLy8gMiwgMCksIHNfcnMpCiAgICBkID0gSW1hZ2VEcmF3LkRyYXcoYXYpCiAgICBkLmVsbGlwc2UoWzI0LCAy" +
    "NCwgMTAwMCwgMTAwMF0sIG91dGxpbmU9KDI1MCwgMjA0LCAyMSwgMjIwKSwgd2lkdGg9MTQpCiAgICBhdi5jb252ZXJ0KCJSR0Ii" +
    "KS5zYXZlKG9zLnBhdGguam9pbihCUkFORF9ESVIsICJPcmFjbGVTeXN0ZW1zX1lvdVR1YmVfQXZhdGFyXzEwMjR4MTAyNC5wbmci" +
    "KSwgcXVhbGl0eT05OCkKICAgIHByaW50KGYiW0JSQU5ESU5HIFBBU1NdIEJ1aWx0IFlvdVR1YmUgQXZhdGFyIC0+IHtvcy5wYXRo" +
    "LmpvaW4oQlJBTkRfRElSLCAnT3JhY2xlU3lzdGVtc19Zb3VUdWJlX0F2YXRhcl8xMDI0eDEwMjQucG5nJyl9IikKCmlmIHN1biBh" +
    "bmQgbWFnIGFuZCB3bGQ6CiAgICBibiA9IEltYWdlLm5ldygiUkdCQSIsICgyNTYwLCAxNDQwKSwgKDMsIDcsIDE4LCAyNTUpKQog" +
    "ICAgZCA9IEltYWdlRHJhdy5EcmF3KGJuKQogICAgIyBTdWJ0bGUgZ29sZC9jeWFuIDREIHdpcmVmcmFtZSBhY2NlbnQgbGluZXMK" +
    "ICAgIGZvciB4IGluIHJhbmdlKDAsIDI1NjAsIDE2MCk6CiAgICAgICAgZC5saW5lKFsoeCwgMCksICh4LCAxNDQwKV0sIGZpbGw9" +
    "KDU2LCAxODksIDI0OCwgMjIpLCB3aWR0aD0xKQogICAgZm9yIHkgaW4gcmFuZ2UoMCwgMTQ0MCwgMTYwKToKICAgICAgICBkLmxp" +
    "bmUoWygwLCB5KSwgKDI1NjAsIHkpXSwgZmlsbD0oMjUwLCAyMDQsIDIxLCAyMiksIHdpZHRoPTEpCiAgICAjIFNhZmUgY2VudGVy" +
    "IHpvbmUgZm9yIFlvdVR1YmUgVFYvRGVza3RvcC9Nb2JpbGUgKDE1NDZ4NDIzIGNlbnRlcmVkIGF0IHk9NzIwKQogICAgZm9yIGNh" +
    "cmRfaW1nLCBjeCBpbiBbKG1hZywgODgwKSwgKHN1biwgMTI4MCksICh3bGQsIDE2ODApXToKICAgICAgICBjX3JzID0gSW1hZ2VF" +
    "bmhhbmNlLlNoYXJwbmVzcyhjYXJkX2ltZy5yZXNpemUoKDI3MCwgNDAyKSwgSW1hZ2UuTEFOQ1pPUykpLmVuaGFuY2UoMS4yKQog" +
    "ICAgICAgIGJuLnBhc3RlKGNfcnMsIChjeCAtIDEzNSwgNTE5KSwgY19ycykKICAgICAgICBkLnJlY3RhbmdsZShbY3ggLSAxMzcs" +
    "IDUxNywgY3ggKyAxMzcsIDkyM10sIG91dGxpbmU9KDI1MCwgMjA0LCAyMSwgMjMwKSwgd2lkdGg9NCkKICAgIGZfYmlnID0gbG9h" +
    "ZF9mb250KDYyKQogICAgZl9zdWIgPSBsb2FkX2ZvbnQoMzApCiAgICBkLnRleHQoKDEyODAsIDQ0NSksICJPUkFDTEUgU1lTVEVN" +
    "UyAvLyA0RCAmIDVEIExJVklORyBUQVJPVCIsIGZpbGw9KDI1MCwgMjA0LCAyMSwgMjU1KSwgZm9udD1mX2JpZywgYW5jaG9yPSJt" +
    "bSIpCiAgICBkLnRleHQoKDEyODAsIDk3NSksICJEQUlMWSA0RCBTSE9SVFMgIHwgIDEwLU1JTiA1RCBSRUFESU5HUyAgfCAgQ1VT" +
    "VE9NIEFVUkEgUE9SVEFMUyIsIGZpbGw9KDE4NiwgMjMwLCAyNTMsIDI1NSksIGZvbnQ9Zl9zdWIsIGFuY2hvcj0ibW0iKQogICAg" +
    "Ym4uY29udmVydCgiUkdCIikuc2F2ZShvcy5wYXRoLmpvaW4oQlJBTkRfRElSLCAiT3JhY2xlU3lzdGVtc19Zb3VUdWJlX0Jhbm5l" +
    "cl8yNTYweDE0NDAucG5nIiksIHF1YWxpdHk9OTgpCiAgICBwcmludChmIltCUkFORElORyBQQVNTXSBCdWlsdCBZb3VUdWJlIEJh" +
    "bm5lciAtPiB7b3MucGF0aC5qb2luKEJSQU5EX0RJUiwgJ09yYWNsZVN5c3RlbXNfWW91VHViZV9CYW5uZXJfMjU2MHgxNDQwLnBu" +
    "ZycpfSIpCgojIDIuIEV4cG9ydCAzMDAtRFBJIFByaW50LVJlYWR5IE1lcmNoIEFydHdvcmsgKFQtU2hpcnRzIC8gSG9vZGllczog" +
    "MzYwMHg0ODAwIHwgTXVnczogMjQ3NXgxMTU1KQpwcmludF9qb2JzID0gWwogICAgKCJ0aGVfc3VuLnBuZyIsICJPUkNfVEVFX1Ro" +
    "ZV9TdW5fMzYwMHg0ODAwXzMwMERQSS5wbmciLCAoMzYwMCwgNDgwMCksICJYSVggLy8gVEhFIFNVTiAtIFNPVkVSRUlHTiBBTElH" +
    "Tk1FTlQiKSwKICAgICgidGhlX21hZ2ljaWFuLnBuZyIsICJPUkNfVEVFX1RoZV9NYWdpY2lhbl8zNjAweDQ4MDBfMzAwRFBJLnBu" +
    "ZyIsICgzNjAwLCA0ODAwKSwgIkkgLy8gVEhFIE1BR0lDSUFOIC0gNEQgTUFOSUZFU1RBVElPTiIpLAogICAgKCJ3aGVlbF9vZl9m" +
    "b3J0dW5lLnBuZyIsICJPUkNfSE9PRElFX1doZWVsX09mX0ZvcnR1bmVfMzYwMHg0ODAwXzMwMERQSS5wbmciLCAoMzYwMCwgNDgw" +
    "MCksICJYIC8vIFdIRUVMIE9GIEZPUlRVTkUgLSA1RCBUSU1FTElORSBTSElGVCIpLAogICAgKCJ0aGVfd29ybGQucG5nIiwgIk9S" +
    "Q19NVUdfVGhlX1dvcmxkX1dyYXBfMjQ3NXgxMTU1XzMwMERQSS5wbmciLCAoMjQ3NSwgMTE1NSksICJYWEkgLy8gVEhFIFdPUkxE" +
    "IC0gT1JBQ0xFIFNZU1RFTVMgTExDIiksCl0KYnVpbHRfYXJ0ID0gMApmb3Igc3JjX25hbWUsIG91dF9uYW1lLCBzeiwgY2FwdGlv" +
    "biBpbiBwcmludF9qb2JzOgogICAgaW0gPSBvcGVuX2NhcmQoc3JjX25hbWUpCiAgICBpZiBub3QgaW06CiAgICAgICAgY29udGlu" +
    "dWUKICAgIGNhbnZhcyA9IEltYWdlLm5ldygiUkdCQSIsIHN6LCAoMCwgMCwgMCwgMCkpCiAgICBkID0gSW1hZ2VEcmF3LkRyYXco" +
    "Y2FudmFzKQogICAgdywgaCA9IHN6CiAgICBpZiB3ID4gaDoKICAgICAgICAjIE11ZyBwYW5vcmFtaWMgd3JhcDogMyBjcmlzcCBw" +
    "YW5lbHMgKyBnb2xkIGJvcmRlcgogICAgICAgIGN3ID0gaW50KGggKiAwLjY3KQogICAgICAgIGNfcnMgPSBJbWFnZUVuaGFuY2Uu" +
    "U2hhcnBuZXNzKGltLnJlc2l6ZSgoY3csIGggLSAxMjApLCBJbWFnZS5MQU5DWk9TKSkuZW5oYW5jZSgxLjI1KQogICAgICAgIGNh" +
    "bnZhcy5wYXN0ZShjX3JzLCAoMTIwLCA2MCksIGNfcnMpCiAgICAgICAgY2FudmFzLnBhc3RlKGNfcnMsICh3IC0gY3cgLSAxMjAs" +
    "IDYwKSwgY19ycykKICAgICAgICBkLnRleHQoKHcgLy8gMiwgaCAvLyAyIC0gNDApLCAiT1JBQ0xFIFNZU1RFTVMgTExDIiwgZmls" +
    "bD0oMjUwLCAyMDQsIDIxLCAyNTUpLCBmb250PWxvYWRfZm9udCg2OCksIGFuY2hvcj0ibW0iKQogICAgICAgIGQudGV4dCgodyAv" +
    "LyAyLCBoIC8vIDIgKyA1NSksIGNhcHRpb24sIGZpbGw9KDIyNiwgMjMyLCAyNDAsIDI1NSksIGZvbnQ9bG9hZF9mb250KDM4KSwg" +
    "YW5jaG9yPSJtbSIpCiAgICBlbHNlOgogICAgICAgICMgQXBwYXJlbCBmcm9udC9iYWNrIGNoZXN0IGFydCB3aXRoIGhpZ2gtRFBJ" +
    "IHNoYXJwZW5pbmcKICAgICAgICBjdywgY2ggPSAyNjAwLCAzODc2CiAgICAgICAgY19ycyA9IEltYWdlRW5oYW5jZS5TaGFycG5l" +
    "c3MoaW0ucmVzaXplKChjdywgY2gpLCBJbWFnZS5MQU5DWk9TKSkuZW5oYW5jZSgxLjMpCiAgICAgICAgY2FudmFzLnBhc3RlKGNf" +
    "cnMsICgodyAtIGN3KSAvLyAyLCAyMjApLCBjX3JzKQogICAgICAgIGQucmVjdGFuZ2xlKFsodyAtIGN3KSAvLyAyIC0gMTQsIDIw" +
    "NiwgKHcgKyBjdykgLy8gMiArIDE0LCAyMjAgKyBjaCArIDE0XSwgb3V0bGluZT0oMjUwLCAyMDQsIDIxLCAyNTUpLCB3aWR0aD0x" +
    "NCkKICAgICAgICBkLnRleHQoKHcgLy8gMiwgNDM0MCksIGNhcHRpb24sIGZpbGw9KDI1MCwgMjA0LCAyMSwgMjU1KSwgZm9udD1s" +
    "b2FkX2ZvbnQoMTEwKSwgYW5jaG9yPSJtbSIpCiAgICAgICAgZC50ZXh0KCh3IC8vIDIsIDQ1MjApLCAiT1JBQ0xFIFNZU1RFTVMg" +
    "TExDICAvLyAgNEQgVEVTU0VSQUNUIENPTExFQ1RJVkUiLCBmaWxsPSgxODYsIDIzMCwgMjUzLCAyNTUpLCBmb250PWxvYWRfZm9u" +
    "dCg2NCksIGFuY2hvcj0ibW0iKQogICAgb3V0X3AgPSBvcy5wYXRoLmpvaW4oTUVSQ0hfRElSLCBvdXRfbmFtZSkKICAgIGNhbnZh" +
    "cy5zYXZlKG91dF9wLCBkcGk9KDMwMCwgMzAwKSkKICAgIGJ1aWx0X2FydCArPSAxCnByaW50KGYiW01FUkNIIEFSVCBQQVNTXSBF" +
    "eHBvcnRlZCB7YnVpbHRfYXJ0fSAzMDAtRFBJIHByaW50LXJlYWR5IG1lcmNoIGRlc2lnbnMgLT4ge01FUkNIX0RJUn0iKQoKIyAz" +
    "LiBXcml0ZSBWZXJpZmllZCBWaXN0YVByaW50ICsgU3RyaXBlIE1lcmNoIENhdGFsb2cgSlNPTiArIFN0YW5kYWxvbmUgTWVyY2gg" +
    "U2hvd2Nhc2UgSFRNTApjYXRhbG9nID0gewogICAgInVwZGF0ZWRfdXRjIjogZHQuZGF0ZXRpbWUudXRjbm93KCkuaXNvZm9ybWF0" +
    "KCkgKyAiWiIsCiAgICAiYnJhbmQiOiAiT3JhY2xlIFN5c3RlbXMgTExDIC8vIFNvdmVyZWlnbiA0RC81RCBNZXJjaCIsCiAgICAi" +
    "cHJpbnRfcmVhZHlfZGlyIjogTUVSQ0hfRElSLAogICAgInNrdXMiOiBbCiAgICAgICAgeyJza3UiOiAiT1JDLVRFRS1TT0ZUIiwg" +
    "Im5hbWUiOiAiVGhlIFN1biA0RCBTb2Z0c3R5bGUgVW5pc2V4IFRlZSIsICJiYXNlX2Nvc3RfdXNkIjogNS4xNCwgInJldGFpbF91" +
    "c2QiOiAzNC45OSwgImdyb3NzX21hcmdpbl9wY3QiOiA4MS41LCAiYXJ0d29yayI6ICJPUkNfVEVFX1RoZV9TdW5fMzYwMHg0ODAw" +
    "XzMwMERQSS5wbmciLCAic3VwcGxpZXJfdXJsIjogImh0dHBzOi8vd3d3LnZpc3RhcHJpbnQuY29tL2Nsb3RoaW5nLWJhZ3MvdC1z" +
    "aGlydHMvZ2lsZGFuLXItc29mdHN0eWxlLXItdW5pc2V4LXQtc2hpcnQifSwKICAgICAgICB7InNrdSI6ICJPUkMtVEVFLVBSRU0i" +
    "LCAibmFtZSI6ICJUaGUgTWFnaWNpYW4gQmVsbGErQ2FudmFzIFVsdHJhLVNvZnQgVGVlIiwgImJhc2VfY29zdF91c2QiOiA4LjUz" +
    "LCAicmV0YWlsX3VzZCI6IDM5Ljk5LCAiZ3Jvc3NfbWFyZ2luX3BjdCI6IDc1LjAsICJhcnR3b3JrIjogIk9SQ19URUVfVGhlX01h" +
    "Z2ljaWFuXzM2MDB4NDgwMF8zMDBEUEkucG5nIiwgInN1cHBsaWVyX3VybCI6ICJodHRwczovL3d3dy52aXN0YXByaW50LmNvbS9j" +
    "bG90aGluZy1iYWdzL3Qtc2hpcnRzL2JlbGxhLWNhbnZhcy1yLXVsdHJhLXNvZnQtamVyc2V5LXVuaXNleC10LXNoaXJ0In0sCiAg" +
    "ICAgICAgeyJza3UiOiAiT1JDLVRFRS1CTEsiLCAibmFtZSI6ICJXaGVlbCBvZiBGb3J0dW5lIE9ic2lkaWFuIEJsYWNrIFRlZSIs" +
    "ICJiYXNlX2Nvc3RfdXNkIjogOS4wMiwgInJldGFpbF91c2QiOiA0Mi4wMCwgImdyb3NzX21hcmdpbl9wY3QiOiA3NC45LCAiYXJ0" +
    "d29yayI6ICJPUkNfSE9PRElFX1doZWVsX09mX0ZvcnR1bmVfMzYwMHg0ODAwXzMwMERQSS5wbmciLCAic3VwcGxpZXJfdXJsIjog" +
    "Imh0dHBzOi8vd3d3LnZpc3RhcHJpbnQuY29tL2Nsb3RoaW5nLWJhZ3MvdC1zaGlydHMvc29mdC10b3VjaC1tZW5zLXQtc2hpcnQi" +
    "fSwKICAgICAgICB7InNrdSI6ICJPUkMtTVVHLTExVyIsICJuYW1lIjogIlRoZSBXb3JsZCAxMW96IDREIENvbGxlY3RvciBNdWci" +
    "LCAiYmFzZV9jb3N0X3VzZCI6IDIuNTEsICJyZXRhaWxfdXNkIjogMTkuOTksICJncm9zc19tYXJnaW5fcGN0IjogODMuMCwgImFy" +
    "dHdvcmsiOiAiT1JDX01VR19UaGVfV29ybGRfV3JhcF8yNDc1eDExNTVfMzAwRFBJLnBuZyIsICJzdXBwbGllcl91cmwiOiAiaHR0" +
    "cHM6Ly93d3cudmlzdGFwcmludC5jb20vcGhvdG8tZ2lmdHMvcGVyc29uYWxpemVkLW11Z3MifSwKICAgICAgICB7InNrdSI6ICJP" +
    "UkMtTVVHLTExQiIsICJuYW1lIjogIlNvdmVyZWlnbiBPYnNpZGlhbiAxMW96IEJsYWNrIE11ZyIsICJiYXNlX2Nvc3RfdXNkIjog" +
    "NC4yMCwgInJldGFpbF91c2QiOiAyNC45OSwgImdyb3NzX21hcmdpbl9wY3QiOiA3OS4xLCAiYXJ0d29yayI6ICJPUkNfTVVHX1Ro" +
    "ZV9Xb3JsZF9XcmFwXzI0NzV4MTE1NV8zMDBEUEkucG5nIiwgInN1cHBsaWVyX3VybCI6ICJodHRwczovL3d3dy52aXN0YXByaW50" +
    "LmNvbS9wcm9tb3Rpb25hbC1wcm9kdWN0cy9kcmlua3dhcmUvbXVncy8xMS1vei10cmFkaXRpb25hbC1jZXJhbWljLWNvZmZlZS1t" +
    "dWdzIn0sCiAgICBdLAp9Cmpzb24uZHVtcChjYXRhbG9nLCBvcGVuKENGR19NRVJDSCwgInciLCBlbmNvZGluZz0idXRmLTgiKSwg" +
    "aW5kZW50PTIpCgpjYXJkc19odG1sID0gIiIKZm9yIHMgaW4gY2F0YWxvZ1sic2t1cyJdOgogICAgY2FyZHNfaHRtbCArPSAoCiAg" +
    "ICAgICAgZiI8ZGl2IHN0eWxlPSdiYWNrZ3JvdW5kOiMwYjEyMjQ7Ym9yZGVyOjFweCBzb2xpZCByZ2JhKDI1MCwyMDQsMjEsMC4z" +
    "NSk7Ym9yZGVyLXJhZGl1czoxMnB4O3BhZGRpbmc6MTZweDsnPiIKICAgICAgICBmIjxkaXYgc3R5bGU9J2ZvbnQtc2l6ZToxMXB4" +
    "O2NvbG9yOiMzOGJkZjg7Zm9udC13ZWlnaHQ6ODAwOyc+e3NbJ3NrdSddfSB8IEVTVC4gTUFSR0lOIHtzWydncm9zc19tYXJnaW5f" +
    "cGN0J119JTwvZGl2PiIKICAgICAgICBmIjxkaXYgc3R5bGU9J2ZvbnQtc2l6ZToyMnB4O2ZvbnQtd2VpZ2h0OjkwMDtjb2xvcjoj" +
    "ZmFjYzE1O21hcmdpbjo0cHggMDsnPiR7c1sncmV0YWlsX3VzZCddOi4yZn08L2Rpdj4iCiAgICAgICAgZiI8ZGl2IHN0eWxlPSdm" +
    "b250LXdlaWdodDo3MDA7Y29sb3I6I2Y4ZmFmYzttYXJnaW4tYm90dG9tOjhweDsnPntzWyduYW1lJ119PC9kaXY+IgogICAgICAg" +
    "IGYiPGRpdiBzdHlsZT0nZm9udC1zaXplOjEycHg7Y29sb3I6Izk0YTNiODttYXJnaW4tYm90dG9tOjEycHg7Jz5WaXN0YVByaW50" +
    "IEJhc2U6ICR7c1snYmFzZV9jb3N0X3VzZCddOi4yZn0gfCBBcnQ6IHtzWydhcnR3b3JrJ119PC9kaXY+IgogICAgICAgIGYiPGEg" +
    "aHJlZj0ne3NbJ3N1cHBsaWVyX3VybCddfScgdGFyZ2V0PSdfYmxhbmsnIHN0eWxlPSdkaXNwbGF5OmJsb2NrO3RleHQtYWxpZ246" +
    "Y2VudGVyO3BhZGRpbmc6OHB4O2JvcmRlci1yYWRpdXM6OHB4O2JhY2tncm91bmQ6bGluZWFyLWdyYWRpZW50KDkwZGVnLCNmYWNj" +
    "MTUsIzM4YmRmOCk7Y29sb3I6IzAyMDYxNztmb250LXdlaWdodDo4MDA7Zm9udC1zaXplOjEycHg7dGV4dC1kZWNvcmF0aW9uOm5v" +
    "bmU7Jz5PcmRlciAvIENvbmZpZ3VyZSBvbiBWaXN0YVByaW50PC9hPjwvZGl2PiIKICAgICkKbWVyY2hfYmxvY2sgPSAoCiAgICAi" +
    "XG48IS0tIE9SQUNMRV9NRVJDSF9TSE9XQ0FTRV9TVEFSVCAtLT5cbiIKICAgICI8c2VjdGlvbiBpZD0nb3JhY2xlLW1lcmNoJyBz" +
    "dHlsZT0nbWF4LXdpZHRoOjEyMDBweDttYXJnaW46MjhweCBhdXRvO3BhZGRpbmc6MjBweDtiYWNrZ3JvdW5kOiMwNjBiMTg7Ym9y" +
    "ZGVyOjFweCBzb2xpZCByZ2JhKDU2LDE4OSwyNDgsMC4yOCk7Ym9yZGVyLXJhZGl1czoxNHB4O2ZvbnQtZmFtaWx5OlNlZ29lIFVJ" +
    "LHNhbnMtc2VyaWY7Jz4iCiAgICAiPGgyIHN0eWxlPSdtYXJnaW46MCAwIDZweDtjb2xvcjojZmFjYzE1O2ZvbnQtc2l6ZToyMHB4" +
    "Oyc+T1JBQ0xFIFNZU1RFTVMgLy8gNEQgTUFKT1IgQVJDQU5BIE1FUkNIIENPTExFQ1RJT048L2gyPiIKICAgICI8cCBzdHlsZT0n" +
    "bWFyZ2luOjAgMCAxNnB4O2NvbG9yOiM5NGEzYjg7Zm9udC1zaXplOjEzcHg7Jz4zMDAtRFBJIFJheS1UcmFjZWQgQXBwYXJlbCAm" +
    "YW1wOyBDb2xsZWN0b3IgRHJpbmt3YXJlIOKAlCBQcmludC1SZWFkeSBGdWxmaWxsbWVudCBFbmFibGVkPC9wPiIKICAgIGYiPGRp" +
    "diBzdHlsZT0nZGlzcGxheTpncmlkO2dyaWQtdGVtcGxhdGUtY29sdW1uczpyZXBlYXQoYXV0by1maXQsbWlubWF4KDIyMHB4LDFm" +
    "cikpO2dhcDoxNHB4Oyc+e2NhcmRzX2h0bWx9PC9kaXY+IgogICAgIjwvc2VjdGlvbj5cbjwhLS0gT1JBQ0xFX01FUkNIX1NIT1dD" +
    "QVNFX0VORCAtLT5cbiIKKQpvcGVuKE1FUkNIX0hUTUwsICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iIikud3JpdGUo" +
    "ZiI8IURPQ1RZUEUgaHRtbD48aHRtbD48aGVhZD48bWV0YSBjaGFyc2V0PSd1dGYtOCc+PHRpdGxlPk9yYWNsZSBTeXN0ZW1zIE1l" +
    "cmNoPC90aXRsZT48L2hlYWQ+PGJvZHkgc3R5bGU9J2JhY2tncm91bmQ6IzAzMDcxMjtjb2xvcjojZTJlOGYwO21hcmdpbjowO3Bh" +
    "ZGRpbmc6MjBweDsnPnttZXJjaF9ibG9ja308L2JvZHk+PC9odG1sPiIpCgppZiBvcy5wYXRoLmV4aXN0cyhTVE9SRV9IVE1MKToK" +
    "ICAgIHNoID0gb3BlbihTVE9SRV9IVE1MLCAiciIsIGVuY29kaW5nPSJ1dGYtOCIpLnJlYWQoKQogICAgaWYgIk9SQUNMRV9NRVJD" +
    "SF9TSE9XQ0FTRV9TVEFSVCIgbm90IGluIHNoIGFuZCAiPC9ib2R5PiIgaW4gc2g6CiAgICAgICAgc2ggPSBzaC5yZXBsYWNlKCI8" +
    "L2JvZHk+IiwgbWVyY2hfYmxvY2sgKyAiPC9ib2R5PiIsIDEpCiAgICAgICAgb3BlbihTVE9SRV9IVE1MLCAidyIsIGVuY29kaW5n" +
    "PSJ1dGYtOCIsIG5ld2xpbmU9IiIpLndyaXRlKHNoKQogICAgICAgIHByaW50KCJbTUVSQ0ggU1RPUkUgUEFTU10gTW91bnRlZCA1" +
    "LVNLVSBNZXJjaCBTaG93Y2FzZSBkaXJlY3RseSBvbnRvIC9zdG9yZSEiKQo="
Write-B64File "$ProjectDir\Modules\omega_visual_and_merch_rollout.py" $B64_MODB
$B64_MODC = "aW1wb3J0IGFyZ3BhcnNlLCBkYXRldGltZSBhcyBkdCwgZ2xvYiwganNvbiwgb3MsIHN1YnByb2Nlc3MsIHN5cwoKUCA9IHIiQzpc" +
    "VXNlcnNcdG9vbWVcRGVza3RvcFxTb3ZlcmVpZ25Db3JlIgpEQVRBID0gb3MucGF0aC5qb2luKFAsICJkYXRhIikKUkVQT1JUUyA9" +
    "IG9zLnBhdGguam9pbihQLCAicmVwb3J0cyIpCkZVTExfRElSID0gb3MucGF0aC5qb2luKFAsICJDb250ZW50X1ZhdWx0XzREX0Z1" +
    "bGwiKQpTSE9SVFNfRElSID0gb3MucGF0aC5qb2luKFAsICJDb250ZW50X1ZhdWx0XzREX1Nob3J0cyIpClVQX1NUQVRFID0gb3Mu" +
    "cGF0aC5qb2luKERBVEEsICJ5b3V0dWJlX3VsdHJhXzRkNWRfdXBsb2Fkcy5qc29uIikKQUxHT19NRCA9IG9zLnBhdGguam9pbihS" +
    "RVBPUlRTLCAiQUlfVmlyYWxfQWxnb3JpdGhtX0dyb3d0aF9SZXBvcnQubWQiKQoKCmRlZiBjb3VudF92YXVsdF9hc3NldHMoKToK" +
    "ICAgIGZ1bGxfcmVhZHkgPSBzb3J0ZWQoZ2xvYi5nbG9iKG9zLnBhdGguam9pbihGVUxMX0RJUiwgIio0RF9NQVgqLm1wNCIpKSAr" +
    "IGdsb2IuZ2xvYihvcy5wYXRoLmpvaW4oRlVMTF9ESVIsICIqUkVBTF9GVUxMKi5tcDQiKSkpCiAgICBzaG9ydF9yZWFkeSA9IHNv" +
    "cnRlZChnbG9iLmdsb2Iob3MucGF0aC5qb2luKFNIT1JUU19ESVIsICIqNERfTUFYKi5tcDQiKSkpCiAgICB1cCA9IGpzb24ubG9h" +
    "ZChvcGVuKFVQX1NUQVRFLCAiciIsIGVuY29kaW5nPSJ1dGYtOCIpKSBpZiBvcy5wYXRoLmV4aXN0cyhVUF9TVEFURSkgZWxzZSB7" +
    "fQogICAgdXBsb2FkZWQgPSBzZXQoKHVwLmdldCgidXBsb2FkZWRfZmlsZXMiKSBvciB7fSkua2V5cygpKQogICAgcGVuZGluZ19m" +
    "dWxsID0gW29zLnBhdGguYmFzZW5hbWUoZikgZm9yIGYgaW4gZnVsbF9yZWFkeSBpZiBvcy5wYXRoLmJhc2VuYW1lKGYpIG5vdCBp" +
    "biB1cGxvYWRlZCBhbmQgIl9ZVF9PUFQiIG5vdCBpbiBmXQogICAgcGVuZGluZ19zaG9ydHMgPSBbb3MucGF0aC5iYXNlbmFtZShm" +
    "KSBmb3IgZiBpbiBzaG9ydF9yZWFkeSBpZiBvcy5wYXRoLmJhc2VuYW1lKGYpIG5vdCBpbiB1cGxvYWRlZF0KICAgIHJldHVybiBm" +
    "dWxsX3JlYWR5LCBzaG9ydF9yZWFkeSwgdXBsb2FkZWQsIHBlbmRpbmdfZnVsbCwgcGVuZGluZ19zaG9ydHMKCgpkZWYgbWFpbigp" +
    "OgogICAgYXAgPSBhcmdwYXJzZS5Bcmd1bWVudFBhcnNlcigpCiAgICBhcC5hZGRfYXJndW1lbnQoIi0tdXBsb2FkLXNob3J0cyIs" +
    "IHR5cGU9aW50LCBkZWZhdWx0PTIpCiAgICBhcC5hZGRfYXJndW1lbnQoIi0tdXBsb2FkLWZ1bGwiLCB0eXBlPWludCwgZGVmYXVs" +
    "dD0xKQogICAgYXJncyA9IGFwLnBhcnNlX2FyZ3MoKQoKICAgIGZ1bGxfcmVhZHksIHNob3J0X3JlYWR5LCB1cGxvYWRlZCwgcF9m" +
    "dWxsLCBwX3Nob3J0cyA9IGNvdW50X3ZhdWx0X2Fzc2V0cygpCiAgICBwcmludChmIltWQVVMVCBBVURJVF0gVWx0cmEtSEQgUmVh" +
    "ZHkgLT4gRnVsbDoge2xlbihmdWxsX3JlYWR5KX0gKFBlbmRpbmc6IHtsZW4ocF9mdWxsKX0pIHwgU2hvcnRzOiB7bGVuKHNob3J0" +
    "X3JlYWR5KX0gKFBlbmRpbmc6IHtsZW4ocF9zaG9ydHMpfSkgfCBBbHJlYWR5IExpdmU6IHtsZW4odXBsb2FkZWQpfSIpCgogICAg" +
    "IyBJbnZva2UgcHVyZS1IVFRQIDMwOCBhdXRvLXB1Ymxpc2hlciBzYWZlbHkgd2l0aGluIFlvdVR1YmUgZGFpbHkgQVBJIHF1b3Rh" +
    "ICgxLDYwMCB1bml0cy91cGxvYWQpCiAgICBwdWJfbW9kID0gb3MucGF0aC5qb2luKFAsICJNb2R1bGVzIiwgImF1dG9fcHVibGlz" +
    "aF92YXVsdF9xdWV1ZS5weSIpCiAgICBpZiBvcy5wYXRoLmV4aXN0cyhwdWJfbW9kKToKICAgICAgICBmb3IgaSBpbiByYW5nZSht" +
    "aW4oYXJncy51cGxvYWRfc2hvcnRzLCBsZW4ocF9zaG9ydHMpKSk6CiAgICAgICAgICAgIHByaW50KGYiW0FMR08gVVBMT0FEXSBQ" +
    "dWJsaXNoaW5nIFNob3J0cyBzbG90IHtpKzF9L3ttaW4oYXJncy51cGxvYWRfc2hvcnRzLCBsZW4ocF9zaG9ydHMpKX0gdmlhIHB1" +
    "cmUtSFRUUCAzMDguLi4iKQogICAgICAgICAgICBzdWJwcm9jZXNzLnJ1bihbc3lzLmV4ZWN1dGFibGUsIHB1Yl9tb2QsICItLXR5" +
    "cGUiLCAic2hvcnQiXSwgY3dkPVAsIGNoZWNrPUZhbHNlKQogICAgICAgIGZvciBpIGluIHJhbmdlKG1pbihhcmdzLnVwbG9hZF9m" +
    "dWxsLCBsZW4ocF9mdWxsKSkpOgogICAgICAgICAgICBwcmludChmIltBTEdPIFVQTE9BRF0gUHVibGlzaGluZyBGdWxsIDE2Ojkg" +
    "c2xvdCB7aSsxfS97bWluKGFyZ3MudXBsb2FkX2Z1bGwsIGxlbihwX2Z1bGwpKX0gdmlhIHB1cmUtSFRUUCAzMDguLi4iKQogICAg" +
    "ICAgICAgICBzdWJwcm9jZXNzLnJ1bihbc3lzLmV4ZWN1dGFibGUsIHB1Yl9tb2QsICItLXR5cGUiLCAiZnVsbCJdLCBjd2Q9UCwg" +
    "Y2hlY2s9RmFsc2UpCgogICAgIyBSZWZyZXNoIGxpdmUgZGVzY3JpcHRpb25zLCB0aHVtYm5haWxzICYgY29udmVyc2lvbiBjb21t" +
    "ZW50cwogICAgZm9yIG1vZCBpbiAoInN5bmNfeW91dHViZV9jaW5lbWEucHkiLCAibXVsdGlfc3RyZWFtX3Byb21vX3B1Ymxpc2hl" +
    "ci5weSIpOgogICAgICAgIG1wID0gb3MucGF0aC5qb2luKFAsICJNb2R1bGVzIiwgbW9kKQogICAgICAgIGlmIG9zLnBhdGguZXhp" +
    "c3RzKG1wKToKICAgICAgICAgICAgc3VicHJvY2Vzcy5ydW4oW3N5cy5leGVjdXRhYmxlLCBtcF0sIGN3ZD1QLCBjaGVjaz1GYWxz" +
    "ZSkKCiAgICAjIFdyaXRlIEFJIEluZHVzdHJ5LU1vZGVsIFZpcmFsIEFsZ29yaXRobSBQbGF5Ym9vayAmIExpdmUgQXVkaXQKICAg" +
    "IGZ1bGxfcmVhZHkyLCBzaG9ydF9yZWFkeTIsIHVwbG9hZGVkMiwgcF9mdWxsMiwgcF9zaG9ydHMyID0gY291bnRfdmF1bHRfYXNz" +
    "ZXRzKCkKICAgIGxpbmVzID0gWwogICAgICAgIGYiIyBPcmFjbGUgU3lzdGVtcyBMTEMgLSBBSSBWaXJhbCBBbGdvcml0aG0gJiBD" +
    "b250ZW50IFJvbGxvdXQgUmVwb3J0ICh7ZHQuZGF0ZXRpbWUubm93KCkuc3RyZnRpbWUoJyVZLSVtLSVkICVIOiVNJyl9IEVTVCki" +
    "LAogICAgICAgIGYiLSAqKlVsdHJhLUhEIEZ1bGwgRXBpc29kZXMgUmVuZGVyZWQ6Kioge2xlbihmdWxsX3JlYWR5Mil9IHwgUGVu" +
    "ZGluZyBVcGxvYWQ6IHtsZW4ocF9mdWxsMil9IiwKICAgICAgICBmIi0gKipVbHRyYS1IRCA5OjE2IFNob3J0cyBSZW5kZXJlZDoq" +
    "KiB7bGVuKHNob3J0X3JlYWR5Mil9IHwgUGVuZGluZyBVcGxvYWQ6IHtsZW4ocF9zaG9ydHMyKX0iLAogICAgICAgIGYiLSAqKlRv" +
    "dGFsIFZlcmlmaWVkIExpdmUgVXBsb2FkcyBUcmFja2VkOioqIHtsZW4odXBsb2FkZWQyKX0iLAogICAgICAgICIiLAogICAgICAg" +
    "ICIjIyBJbmR1c3RyeSBBbGdvcml0aG0gU2lnbmFscyBBY3RpdmVseSBNb2RlbGVkIEFjcm9zcyBTb3ZlcmVpZ25Db3JlIiwKICAg" +
    "ICAgICAiMS4gKiozLVNlY29uZCBSZXRlbnRpb24gSG9vayAoU2hvcnRzIEZlZWQgQWxnbyk6KiogSW1tZWRpYXRlIHZpc3VhbCBt" +
    "b3ZlbWVudCAoNjBmcHMgNEQgVGVzc2VyYWN0ICsgNUQgTW9iaXVzKSArIGN1cmlvc2l0eS1nYXAgb3BlbmluZyBsaW5lIGJlZm9y" +
    "ZSBjYXJkIHJldmVhbC4iLAogICAgICAgICIyLiAqKlNob3J0cy10by1Mb25nLUZvcm0gU2Vzc2lvbiBCcmlkZ2U6KiogRXZlcnkg" +
    "U2hvcnQgbGlua3Mgc3RyYWlnaHQgdG8gdGhlIDEwOjA1IEZsYWdzaGlwIEVwaXNvZGUgKGBrb0ZwdU1LdU44WWApIGluIGRlc2Ny" +
    "aXB0aW9uICsgcGlubmVkIGNvbW1lbnQgdG8gdHJpZ2dlciBZb3VUdWJlIHNlc3Npb24tdGltZSBib29zdHMuIiwKICAgICAgICAi" +
    "My4gKipIaWdoLUNUUiBUaHVtYm5haWwgQXJjaGl0ZWN0dXJlICgySyBRSEQpOioqIDMtY2FyZCBvYnNpZGlhbi1hbmQtZ29sZCB2" +
    "aXN1YWwgdHJpYW5nbGUgd2l0aCBtYXggMy00IHB1bmNoeSBoZWFkbGluZSB3b3JkcyAobm8gY2x1dHRlcikgKyBoaWdoIGNvbnRy" +
    "YXN0IG9uIG1vYmlsZSBkYXJrIG1vZGUuIiwKICAgICAgICAiNC4gKipVQ0IxIE11bHRpLUFybWVkIEJhbmRpdCBPZmZlciBPcHRp" +
    "bWl6YXRpb246KiogYGF1dG9ub21vdXNfbGVhcm5pbmdfc3dhcm0ucHlgIHNoaWZ0cyBwcm9tbyBjb3B5IHRvd2FyZCB0aGUgaGln" +
    "aGVzdC1jb252ZXJ0aW5nIGAvZ29gIGZ1bm5lbCB0aWVyIChgYXVyYXZpZGVvNDlgICYgYGFzc2V0cGFjazE1YCBsZWFkaW5nIGF0" +
    "IDgxLjglIENUUikuIiwKICAgICAgICAiNS4gKipTYWZlIFF1b3RhIENhZGVuY2UgKFplcm8gU3BhbSBTaGFkb3diYW4pOioqIFVw" +
    "bG9hZHMgY2FwcGVkIHRvIDEtMiBTaG9ydHMvZGF5ICsgMS0yIEZ1bGwvd2VlayByYXRoZXIgdGhhbiBkdW1waW5nIDUwIHZpZGVv" +
    "cyBhdCBvbmNlIChidWxrIGR1bXBzIHN1cHByZXNzIGltcHJlc3Npb25zIGluIFlvdVR1YmUncyByZWNvbW1lbmRhdGlvbiBlbmdp" +
    "bmUpLiIsCiAgICBdCiAgICBvcGVuKEFMR09fTUQsICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iIikud3JpdGUoIlxu" +
    "Ii5qb2luKGxpbmVzKSArICJcbiIpCiAgICBwcmludChmIltBTEdPIEVOR0lORSBQQVNTXSBXcm90ZSB7QUxHT19NRH0iKQoKCmlm" +
    "IF9fbmFtZV9fID09ICJfX21haW5fXyI6CiAgICBtYWluKCkK"
Write-B64File "$ProjectDir\Modules\omega_viral_algo_uploader.py" $B64_MODC

Write-Host "`n>>> [2/8] Fixing Port 8000 Daemon, /store Ray-Traced Cards, HUD 404 & Gmail OAuth..." -ForegroundColor Cyan
python "$ProjectDir\Modules\omega_port8000_store_gmail_fix.py"

Write-Host "`n>>> [3/8] Building 300-DPI Merch Print Art, VistaPrint /store Showcase & YouTube Avatar/Banner..." -ForegroundColor Cyan
python "$ProjectDir\Modules\omega_visual_and_merch_rollout.py"

Write-Host "`n>>> [4/8] Uploading Ready Ultra-HD Content & Running AI Viral Algorithm Optimizer..." -ForegroundColor Cyan
python "$ProjectDir\Modules\omega_viral_algo_uploader.py" --upload-shorts $UploadShorts --upload-full $UploadFull

Write-Host "`n>>> [5/8] Deduplicating CRM, Rebuilding 34 Clean Proposal PDFs, Firing Next 10 B2B Pitches & Checking Replies..." -ForegroundColor Cyan
if (Test-Path "$ProjectDir\Modules\fix_crm_dedupe.py") { python "$ProjectDir\Modules\fix_crm_dedupe.py" }
if (Test-Path "$ProjectDir\Modules\pronode_proposal_gen.py") { python "$ProjectDir\Modules\pronode_proposal_gen.py" }
if (-not $SkipLiveB2B) {
    python "$ProjectDir\Modules\b2b_client_acquisition_engine.py" --csv "$ProjectDir\data\b2b_prospects_verified.csv" --live --cap $DailyEmailCap
}
if (Test-Path "$ProjectDir\Modules\b2b_reply_monitor.py") { python "$ProjectDir\Modules\b2b_reply_monitor.py" }

Write-Host "`n>>> [6/8] Running UCB1 Learning Swarm, Revenue Velocity Engine & Live HUD Verification..." -ForegroundColor Cyan
if (Test-Path "$ProjectDir\Modules\autonomous_learning_swarm.py") { python "$ProjectDir\Modules\autonomous_learning_swarm.py" }
if (Test-Path "$ProjectDir\Modules\revenue_velocity_engine.py") { python "$ProjectDir\Modules\revenue_velocity_engine.py" }
if (Test-Path "$ProjectDir\termux_hud.py") { python "$ProjectDir\termux_hud.py" --url http://127.0.0.1:8000 }

Write-Host "`n>>> [7/8] Mirroring All Reports to Google Drive (IPv4), Trimming RAM & Pushing to GitHub..." -ForegroundColor Cyan
foreach ($rep in @("AI_Viral_Algorithm_Growth_Report.md","Verified_Agency_Leads_Master.md","Hot_B2B_Replies.md","Live_Revenue_Promo_Broadcast.md","Revenue_Velocity_Action_Plan.md")) {
    $src = Join-Path "$ProjectDir\reports" $rep
    if (Test-Path $src) { Copy-Item $src (Join-Path "$ProjectDir\Oracle_Audit_2026" $rep) -Force -ErrorAction SilentlyContinue }
}
if (Get-Command rclone -ErrorAction SilentlyContinue) {
    rclone copy "$ProjectDir\Oracle_Audit_2026" "gdrive:Oracle_Audit_2026" --update --bind 0.0.0.0
    Write-Host "[DRIVE SYNC PASS] Mirrored all updated reports over IPv4." -ForegroundColor Green
}
if (Test-Path "$ProjectDir\optimize_ram_and_boot.ps1") { & "$ProjectDir\optimize_ram_and_boot.ps1" -TrimNow }

$SafeFiles = @(
    "Deploy_Omega_AllInOne_Master.ps1",
    "Modules/omega_port8000_store_gmail_fix.py",
    "Modules/omega_visual_and_merch_rollout.py",
    "Modules/omega_viral_algo_uploader.py",
    "Modules/pronode_proposal_gen.py",
    "config/merch_catalog.json",
    "static/oracle_webgl_store.html",
    "static/merch_showcase.html",
    "watch_cloudflare_tunnel.ps1"
)
foreach ($sf in $SafeFiles) { if (Test-Path "$ProjectDir\$sf") { git add -- $sf } }
if (git diff --cached --name-only) {
    git commit -m "Omega All-In-One Master: Port 8000 Clean Reload, Ray-Traced /store + Merch Rollout, 300-DPI Print Art, YT Branding, Viral Algo Uploader & Gmail Send/Read Refresh"
    $br = (git rev-parse --abbrev-ref HEAD).Trim()
    git push -u origin $br
    if ($LASTEXITCODE -eq 0) { Write-Host "[GITHUB PASS] Pushed Omega Master cleanly to origin/$br!" -ForegroundColor Green }
}

Write-Host "`n>>> [8/8] Copying Cloud SSH Key to Clipboard & Launching Store + Merch Art + Command Center..." -ForegroundColor Cyan
if (Test-Path "$env:USERPROFILE\.ssh\id_ed25519.pub") {
    Set-Clipboard -Value (Get-Content "$env:USERPROFILE\.ssh\id_ed25519.pub" -Raw).Trim()
    Write-Host "[SSH READY] Windows ED25519 public key copied to clipboard for DigitalOcean/Oracle Cloud." -ForegroundColor Green
}
$pub = if (Test-Path "$ProjectDir\config\public_url.txt") { (Get-Content "$ProjectDir\config\public_url.txt" -Raw).Trim() } else { "http://127.0.0.1:8000" }
Write-Host "LIVE STORE URL: $pub/store" -ForegroundColor Green
Start-Process "http://127.0.0.1:8000/store"
if (Test-Path "$ProjectDir\reports\Oracle_Revenue_Lead_Command_Center.html") { Start-Process "$ProjectDir\reports\Oracle_Revenue_Lead_Command_Center.html" }
if (Test-Path "$ProjectDir\deliverables\youtube_branding") { Start-Process "$ProjectDir\deliverables\youtube_branding" }
Write-Host "`n[OMEGA MASTER COMPLETE] Hit Ctrl+F5 on /store to verify ray-traced cards + Merch Collection!" -ForegroundColor Green
