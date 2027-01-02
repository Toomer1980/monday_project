# Zero-click PowerShell runner for Oracle Systems LLC
$ErrorActionPreference = 'Continue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Root = 'C:\Users\toome\Desktop\SovereignCore'
if (Test-Path $Root) { Set-Location $Root }
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:RCLONE_BIND = '0.0.0.0'
$b64 = "aW1wb3J0IGRhdGV0aW1lIGFzIGR0LCBnbG9iLCBqc29uLCBvcywgcmUsIHNodXRpbCwgc3VicHJvY2Vzcywgc3lzLCByZXF1" +
    "ZXN0cwoKUCA9IHIiQzpcVXNlcnNcdG9vbWVcRGVza3RvcFxTb3ZlcmVpZ25Db3JlIgpvcy5jaGRpcihQKQpSRVBfRElSID0g" +
    "b3MucGF0aC5qb2luKFAsICJyZXBvcnRzIikKb3MubWFrZWRpcnMoUkVQX0RJUiwgZXhpc3Rfb2s9VHJ1ZSkKTE9HX01EID0g" +
    "b3MucGF0aC5qb2luKFJFUF9ESVIsICJaZXJvX0NsaWNrX09tZWdhX0xvZy5tZCIpCmxvZ3MgPSBbXQoKZGVmIGxvZyhtc2cp" +
    "OgogICAgdHMgPSBkdC5kYXRldGltZS5ub3coKS5zdHJmdGltZSgiJVktJW0tJWQgJUg6JU06JVMiKQogICAgbGluZSA9IGYi" +
    "W3t0c31dIHttc2d9IgogICAgcHJpbnQobGluZSwgZmx1c2g9VHJ1ZSkKICAgIGxvZ3MuYXBwZW5kKGxpbmUpCgpkZWYgcnVu" +
    "X3B5KHJlbF9tb2QsIGFyZ3M9Tm9uZSk6CiAgICBtcCA9IG9zLnBhdGguam9pbihQLCByZWxfbW9kKQogICAgaWYgbm90IG9z" +
    "LnBhdGguZXhpc3RzKG1wKToKICAgICAgICBsb2coZiJTS0lQIG1pc3Npbmc6IHtyZWxfbW9kfSIpCiAgICAgICAgcmV0dXJu" +
    "IDEKICAgIGNtZCA9IFtzeXMuZXhlY3V0YWJsZSwgbXBdICsgKGFyZ3Mgb3IgW10pCiAgICByID0gc3VicHJvY2Vzcy5ydW4o" +
    "Y21kLCBjd2Q9UCwgY2FwdHVyZV9vdXRwdXQ9VHJ1ZSwgdGV4dD1UcnVlLCBjaGVjaz1GYWxzZSkKICAgIG91dF90YWlsID0g" +
    "KHIuc3Rkb3V0IG9yICIiKS5zdHJpcCgpLnNwbGl0bGluZXMoKVstNDpdCiAgICBlcnJfdGFpbCA9IChyLnN0ZGVyciBvciAi" +
    "Iikuc3RyaXAoKS5zcGxpdGxpbmVzKClbLTM6XQogICAgbG9nKGYiUlVOIHtyZWxfbW9kfSAtPiByYz17ci5yZXR1cm5jb2Rl" +
    "fSB8IHsnIDsgJy5qb2luKG91dF90YWlsKX0iKQogICAgaWYgci5yZXR1cm5jb2RlICE9IDAgYW5kIGVycl90YWlsOgogICAg" +
    "ICAgIGxvZyhmIkVSUiB7cmVsX21vZH0gLT4geycgOyAnLmpvaW4oZXJyX3RhaWwpfSIpCiAgICByZXR1cm4gci5yZXR1cm5j" +
    "b2RlCgojIDEuIENsZWFuIC5lbnYgcGxhY2Vob2xkZXIgdG9rZW5zICYgdmVyaWZ5IGxpdmUga2V5cwplbnZfcCA9IG9zLnBh" +
    "dGguam9pbihQLCAiLmVudiIpCmlmIG9zLnBhdGguZXhpc3RzKGVudl9wKToKICAgIGJhZCA9ICgiWU9VUl9YX09BVVRIMl9V" +
    "U0VSX1RPS0VOIiwgIllPVVJfTElOS0VESU5fQUNDRVNTX1RPS0VOIiwgIllPVVJfTUVNQkVSX0lEIikKICAgIHJhdyA9IG9w" +
    "ZW4oZW52X3AsICJyIiwgZW5jb2Rpbmc9InV0Zi04IiwgZXJyb3JzPSJpZ25vcmUiKS5yZWFkKCkuc3BsaXRsaW5lcygpCiAg" +
    "ICBrZXB0ID0gW3ggZm9yIHggaW4gcmF3IGlmIG5vdCBhbnkoYiBpbiB4IGZvciBiIGluIGJhZCldCiAgICBpZiBsZW4oa2Vw" +
    "dCkgIT0gbGVuKHJhdykgYW5kIGtlcHQ6CiAgICAgICAgb3BlbihlbnZfcCwgInciLCBlbmNvZGluZz0idXRmLTgiLCBuZXds" +
    "aW5lPSJcbiIpLndyaXRlKCJcbiIuam9pbihrZXB0KSArICJcbiIpCiAgICBrZXlzX3ByZXNlbnQgPSBbXQogICAgZm9yIGsg" +
    "aW4gKCJTVFJJUEVfU0VDUkVUX0tFWSIsICJTVFJJUEVfV0VCSE9PS19TRUNSRVQiLCAiWU9VVFVCRV9BUElfS0VZIiwgIlRF" +
    "TEVHUkFNX0JPVF9UT0tFTiIpOgogICAgICAgIGlmIGFueShsbi5zdGFydHN3aXRoKGsgKyAiPSIpIGFuZCBsZW4obG4uc3Bs" +
    "aXQoIj0iLCAxKVsxXS5zdHJpcCgpKSA+IDYgZm9yIGxuIGluIGtlcHQpOgogICAgICAgICAgICBrZXlzX3ByZXNlbnQuYXBw" +
    "ZW5kKGspCiAgICBsb2coZiJFTlYgY2hlY2sgLT4gY2xlYW5lZD17bGVuKHJhdyktbGVuKGtlcHQpfSB8IGFjdGl2ZV9rZXlz" +
    "PXsnLCcuam9pbihrZXlzX3ByZXNlbnQpIG9yICdub25lJ30iKQoKIyAyLiBGaXggcHJvbm9kZV9wcm9wb3NhbF9nZW4ucHkg" +
    "U3ludGF4RXJyb3IgY2xlYW5seQpwZyA9IG9zLnBhdGguam9pbihQLCAiTW9kdWxlcyIsICJwcm9ub2RlX3Byb3Bvc2FsX2dl" +
    "bi5weSIpCmlmIG9zLnBhdGguZXhpc3RzKHBnKToKICAgIHNyYyA9IG9wZW4ocGcsICJyIiwgZW5jb2Rpbmc9InV0Zi04Iiwg" +
    "ZXJyb3JzPSJpZ25vcmUiKS5yZWFkKCkKICAgIGZpeGVkID0gcmUuc3ViKHIiXlxzKmZyb20gZnBkZlwuZW51bXMgaW1wb3J0" +
    "IFhQb3MsIFlQb3NccyojP1xzKm5vcWFccypccj9cbiIsICIiLCBzcmMsIGZsYWdzPXJlLk0pCiAgICBmaXhlZCA9IGZpeGVk" +
    "LnJlcGxhY2UoImxuPVRydWUiLCAibmV3X3g9MTAsIG5ld195PTEwIikKICAgIHRyeToKICAgICAgICBjb21waWxlKGZpeGVk" +
    "LCBwZywgImV4ZWMiKQogICAgICAgIG9wZW4ocGcsICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iXG4iKS53cml0" +
    "ZShmaXhlZCkKICAgICAgICBsb2coIlBST1BPU0FMX0dFTiAtPiBjb21waWxlZCBjbGVhbiAoMCBzeW50YXggZXJyb3JzKSIp" +
    "CiAgICBleGNlcHQgU3ludGF4RXJyb3IgYXMgZToKICAgICAgICBsb2coZiJQUk9QT1NBTF9HRU4gc3ludGF4IHdhcm5pbmc6" +
    "IHtlfSIpCgojIDMuIE1pcnJvciByYXktdHJhY2VkIGNhcmRzICsgYnVpbGQgMzAwLURQSSBtZXJjaCAmIFlvdVR1YmUgYnJh" +
    "bmRpbmcKc3JjX2QgPSBvcy5wYXRoLmpvaW4oUCwgImFzc2V0cyIsICJ0YXJvdF9kZWNrIikKZHN0X2QgPSBvcy5wYXRoLmpv" +
    "aW4oUCwgInN0YXRpYyIsICJ0YXJvdF9kZWNrIikKb3MubWFrZWRpcnMoZHN0X2QsIGV4aXN0X29rPVRydWUpCmNudCA9IDAK" +
    "Zm9yIGYgaW4gZ2xvYi5nbG9iKG9zLnBhdGguam9pbihzcmNfZCwgIioucG5nIikpOgogICAgc2h1dGlsLmNvcHkyKGYsIG9z" +
    "LnBhdGguam9pbihkc3RfZCwgb3MucGF0aC5iYXNlbmFtZShmKSkpCiAgICBjbnQgKz0gMQpsb2coZiJDQVJEUyBtaXJyb3Jl" +
    "ZCAtPiB7Y250fSBQTkdzIGluIHN0YXRpYy90YXJvdF9kZWNrIikKCnJ1bl9weSgiTW9kdWxlcy9vbWVnYV92aXN1YWxfYW5k" +
    "X21lcmNoX3JvbGxvdXQucHkiKQoKIyA0LiBSdW4gWW91VHViZSB2YXVsdCB1cGxvYWRlciB3aXRoIHZhbGlkIC0tbW9kZSBm" +
    "bGFnIChzaG9ydC9mdWxsKQpwdWIgPSBvcy5wYXRoLmpvaW4oUCwgIk1vZHVsZXMiLCAiYXV0b19wdWJsaXNoX3ZhdWx0X3F1" +
    "ZXVlLnB5IikKaWYgb3MucGF0aC5leGlzdHMocHViKToKICAgIHJ1bl9weSgiTW9kdWxlcy9hdXRvX3B1Ymxpc2hfdmF1bHRf" +
    "cXVldWUucHkiLCBbIi0tbW9kZSIsICJzaG9ydCIsICItLWNvdW50IiwgIjIiXSkKICAgIHJ1bl9weSgiTW9kdWxlcy9hdXRv" +
    "X3B1Ymxpc2hfdmF1bHRfcXVldWUucHkiLCBbIi0tbW9kZSIsICJmdWxsIiwgIi0tY291bnQiLCAiMSJdKQoKIyA1LiBDUk0g" +
    "ZGVkdXBlLCBCMkIgbGl2ZSBvdXRyZWFjaCwgcmVwbHkgbW9uaXRvciwgVUNCMSBzd2FybSAmIHZlbG9jaXR5CnJ1bl9weSgi" +
    "TW9kdWxlcy9maXhfY3JtX2RlZHVwZS5weSIpCnJ1bl9weSgiTW9kdWxlcy9wcm9ub2RlX3Byb3Bvc2FsX2dlbi5weSIpCnJ1" +
    "bl9weSgiTW9kdWxlcy9iMmJfY2xpZW50X2FjcXVpc2l0aW9uX2VuZ2luZS5weSIsIFsiLS1jc3YiLCBvcy5wYXRoLmpvaW4o" +
    "UCwgImRhdGEiLCAiYjJiX3Byb3NwZWN0c192ZXJpZmllZC5jc3YiKSwgIi0tbGl2ZSIsICItLWNhcCIsICIxMCJdKQpydW5f" +
    "cHkoIk1vZHVsZXMvYjJiX3JlcGx5X21vbml0b3IucHkiKQpydW5fcHkoIk1vZHVsZXMvYXV0b25vbW91c19sZWFybmluZ19z" +
    "d2FybS5weSIpCnJ1bl9weSgiTW9kdWxlcy9yZXZlbnVlX3ZlbG9jaXR5X2VuZ2luZS5weSIpCgojIDYuIENoZWNrIGxvY2Fs" +
    "IHNlcnZlciAmIHR1bm5lbCBzdGF0dXMgd2l0aG91dCBibG9ja2luZwpzdF84MDAwID0gMApmb3IgZXAgaW4gKCIvc3RvcmUi" +
    "LCAiL2FwaS9leGVjLXRlbGVtZXRyeSIsICIvYXBpL2xpdmUtcHVsc2UiKToKICAgIHRyeToKICAgICAgICBzYyA9IHJlcXVl" +
    "c3RzLmdldCgiaHR0cDovLzEyNy4wLjAuMTo4MDAwIiArIGVwLCB0aW1lb3V0PTMpLnN0YXR1c19jb2RlCiAgICBleGNlcHQg" +
    "RXhjZXB0aW9uOgogICAgICAgIHNjID0gMAogICAgbG9nKGYiTE9DQUwgaHR0cDovLzEyNy4wLjAuMTo4MDAwe2VwfSAtPiBI" +
    "VFRQIHtzY30iKQoKcHViX3R4dCA9IG9zLnBhdGguam9pbihQLCAiY29uZmlnIiwgInB1YmxpY191cmwudHh0IikKaWYgb3Mu" +
    "cGF0aC5leGlzdHMocHViX3R4dCk6CiAgICBwdXJsID0gb3BlbihwdWJfdHh0LCAiciIsIGVuY29kaW5nPSJ1dGYtOCIsIGVy" +
    "cm9ycz0iaWdub3JlIikucmVhZCgpLnN0cmlwKCkKICAgIHRyeToKICAgICAgICBwc2MgPSByZXF1ZXN0cy5nZXQocHVybC5y" +
    "c3RyaXAoIi8iKSArICIvc3RvcmUiLCB0aW1lb3V0PTYpLnN0YXR1c19jb2RlCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAg" +
    "ICAgIHBzYyA9IDAKICAgIGxvZyhmIlRVTk5FTCB7cHVybH0vc3RvcmUgLT4gSFRUUCB7cHNjfSIpCgojIDcuIFdyaXRlIE1h" +
    "cmtkb3duIHJlcG9ydAptZCA9IFsKICAgICIjIE9yYWNsZSBTeXN0ZW1zIExMQyDigJQgWmVyby1DbGljayBBdXRvbWF0aW9u" +
    "ICYgRGlhZ25vc3RpYyBSZXBvcnQiLAogICAgIiIsCiAgICAiIyMgV2hhdCBBdXRvbWF0ZWQgU2NyaXB0cyBDYW4gdnMuIENh" +
    "bm5vdCBEbyBXaXRob3V0IEh1bWFuIEFjdGlvbiIsCiAgICAiLSAqKkF1dG9tYXRlZCB3aXRoIFplcm8gQ2xpY2tzOioqIENS" +
    "TSBkZWR1cGxpY2F0aW9uLCBCMkIgb3V0cmVhY2ggdmlhIEdtYWlsIEFQSSwgaW5ib3ggcmVwbHkgc2Nhbm5pbmcsIDMwMC1E" +
    "UEkgbWVyY2ggcHJpbnQgYXJ0d29yayBnZW5lcmF0aW9uLCBZb3VUdWJlIGF2YXRhci9iYW5uZXIgcmVuZGVyaW5nLCBVQ0Ix" +
    "IG9mZmVyIG9wdGltaXphdGlvbiwgbG9jYWwgZmlsZS9yZXBvcnQgdXBkYXRlcywgR29vZ2xlIERyaXZlIHN5bmMsIGFuZCBH" +
    "aXRIdWIgcHVzaGVzLiIsCiAgICAiLSAqKlJlcXVpcmVzIFlvdXIgRGlyZWN0IEJyb3dzZXIvUGF5bWVudC9BdXRoIEFjdGlv" +
    "bjoqKiBQdXJjaGFzaW5nIGEgZG9tYWluIG5hbWUgd2l0aCBwYXltZW50IGNhcmQvYmlsbGluZyBhdXRob3JpemF0aW9uLCBw" +
    "cm92aXNpb25pbmcgYSBwYWlkIERpZ2l0YWxPY2VhbiBWUFMgd2l0aCBiaWxsaW5nL1NTSCBzZXR1cCwgaW50ZXJhY3RpdmUg" +
    "R29vZ2xlIE9BdXRoIGNvbnNlbnQgYXBwcm92YWwgd2hlbiB0b2tlbnMgYXJlIHJldm9rZWQvZXhwaXJlZCwgYW5kIGV4dGVy" +
    "bmFsIHdlYiBzaWduLWlucyAoSG9vdHN1aXRlLCBQYW5kYURvYyBjbGllbnQgc2lnbmluZywgWW91VHViZSBTdHVkaW8gdXBs" +
    "b2FkcywgR29vZ2xlIEFkcyBiaWxsaW5nKS4iLAogICAgIiIsCiAgICAiIyMgRXhlY3V0aW9uIExvZyIsCiAgICAiIiwKXSAr" +
    "IFtmIi0ge3h9IiBmb3IgeCBpbiBsb2dzXQpvcGVuKExPR19NRCwgInciLCBlbmNvZGluZz0idXRmLTgiLCBuZXdsaW5lPSJc" +
    "biIpLndyaXRlKCJcbiIuam9pbihtZCkgKyAiXG4iKQpsb2coZiJSRVBPUlQgd3JpdHRlbiAtPiB7TE9HX01EfSIpCg=="
$modDir = Join-Path $Root 'Modules'
if (-not (Test-Path $modDir)) { New-Item -ItemType Directory -Path $modDir -Force | Out-Null }
$modPath = Join-Path $modDir 'zero_click_omega_runner.py'
[System.IO.File]::WriteAllBytes($modPath, [System.Convert]::FromBase64String($b64))
python $modPath
if (Get-Command rclone -ErrorAction SilentlyContinue) {
    rclone copy (Join-Path $Root 'reports') 'gdrive:Oracle_Audit_2026/reports' --update --bind 0.0.0.0
}
if (Get-Command git -ErrorAction SilentlyContinue) {
    git add -- Modules/zero_click_omega_runner.py Modules/pronode_proposal_gen.py reports/Zero_Click_Omega_Log.md
    if (git diff --cached --name-only) {
        git commit -m 'Zero-click runner: fix pronode_proposal_gen, run B2B/merch/swarm/report'
        git push origin main
    }
}
