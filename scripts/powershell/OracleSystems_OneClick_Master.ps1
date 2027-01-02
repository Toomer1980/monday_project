# One-Click Master Script for Oracle Systems LLC (PowerShell 5.1 Pure ASCII)
param(
    [int]$EmailCap = 10,
    [int]$RepeatHours = 6,
    [switch]$SkipB2B,
    [switch]$SkipScheduledTask
)
$ErrorActionPreference = 'Continue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = 'C:\Users\toome\Desktop\SovereignCore'
$ModDir = Join-Path $Root 'Modules'
$RepDir = Join-Path $Root 'reports'
New-Item -ItemType Directory -Path $Root, $ModDir, $RepDir -Force | Out-Null
Set-Location $Root

$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:RCLONE_BIND = '0.0.0.0'

$b64Engine = "aW1wb3J0IGFyZ3BhcnNlCmltcG9ydCBkYXRldGltZSBhcyBkdAppbXBvcnQgZ2xvYgppbXBvcnQgaGFzaGxpYgppbXBvcnQg" +
    "anNvbgppbXBvcnQgb3MKaW1wb3J0IHJlCmltcG9ydCBzaHV0aWwKaW1wb3J0IHNxbGl0ZTMKaW1wb3J0IHN1YnByb2Nlc3MK" +
    "aW1wb3J0IHN5cwppbXBvcnQgdXJsbGliLnJlcXVlc3QKCnRyeToKICAgIGZyb20gUElMIGltcG9ydCBJbWFnZSwgSW1hZ2VE" +
    "cmF3LCBJbWFnZUVuaGFuY2UsIEltYWdlRm9udAogICAgSEFTX1BJTCA9IFRydWUKZXhjZXB0IEV4Y2VwdGlvbjoKICAgIEhB" +
    "U19QSUwgPSBGYWxzZQoKCmRlZiB1dGNfbm93X2lzbygpOgogICAgcmV0dXJuIGR0LmRhdGV0aW1lLm5vdyhkdC50aW1lem9u" +
    "ZS51dGMpLnN0cmZ0aW1lKCIlWS0lbS0lZFQlSDolTTolU1oiKQoKCmRlZiBsb2NhbF9ub3dfc3RyKCk6CiAgICByZXR1cm4g" +
    "ZHQuZGF0ZXRpbWUubm93KCkuc3RyZnRpbWUoIiVZLSVtLSVkICVIOiVNOiVTIikKCgpkZWYgbG9hZF9mb250KHNpemUpOgog" +
    "ICAgaWYgbm90IEhBU19QSUw6CiAgICAgICAgcmV0dXJuIE5vbmUKICAgIGZvciBmcCBpbiAoCiAgICAgICAgciJDOlxXaW5k" +
    "b3dzXEZvbnRzXHNlZ29ldWliLnR0ZiIsCiAgICAgICAgciJDOlxXaW5kb3dzXEZvbnRzXGFyaWFsYmQudHRmIiwKICAgICAg" +
    "ICByIkM6XFdpbmRvd3NcRm9udHNcY2FsaWJyaWwudHRmIiwKICAgICk6CiAgICAgICAgaWYgb3MucGF0aC5leGlzdHMoZnAp" +
    "OgogICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICByZXR1cm4gSW1hZ2VGb250LnRydWV0eXBlKGZwLCBzaXplKQog" +
    "ICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICAgICAgcGFzcwogICAgcmV0dXJuIEltYWdlRm9udC5s" +
    "b2FkX2RlZmF1bHQoKQoKCmRlZiBydW5fbW9kdWxlKHJvb3RfZGlyLCByZWxfcGF0aCwgZXh0cmFfYXJncz1Ob25lLCBsb2dz" +
    "PU5vbmUpOgogICAgdGFyZ2V0ID0gb3MucGF0aC5qb2luKHJvb3RfZGlyLCByZWxfcGF0aCkKICAgIGlmIG5vdCBvcy5wYXRo" +
    "LmV4aXN0cyh0YXJnZXQpOgogICAgICAgIG1zZyA9IGYiW1NLSVBdIE1pc3NpbmcgbW9kdWxlOiB7cmVsX3BhdGh9IgogICAg" +
    "ICAgIGlmIGxvZ3MgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIGxvZ3MuYXBwZW5kKG1zZykKICAgICAgICByZXR1cm4gMQog" +
    "ICAgY21kID0gW3N5cy5leGVjdXRhYmxlLCB0YXJnZXRdICsgKGV4dHJhX2FyZ3Mgb3IgW10pCiAgICBwcm9jID0gc3VicHJv" +
    "Y2Vzcy5ydW4oY21kLCBjd2Q9cm9vdF9kaXIsIGNhcHR1cmVfb3V0cHV0PVRydWUsIHRleHQ9VHJ1ZSwgY2hlY2s9RmFsc2Up" +
    "CiAgICB0YWlsX291dCA9ICIgfCAiLmpvaW4oKHByb2Muc3Rkb3V0IG9yICIiKS5zdHJpcCgpLnNwbGl0bGluZXMoKVstMzpd" +
    "KQogICAgdGFpbF9lcnIgPSAiIHwgIi5qb2luKChwcm9jLnN0ZGVyciBvciAiIikuc3RyaXAoKS5zcGxpdGxpbmVzKClbLTI6" +
    "XSkKICAgIG1zZyA9IGYiW01PRCB7cmVsX3BhdGh9XSByYz17cHJvYy5yZXR1cm5jb2RlfSB8IG91dD17dGFpbF9vdXQgb3Ig" +
    "J25vbmUnfSIKICAgIGlmIHByb2MucmV0dXJuY29kZSAhPSAwIGFuZCB0YWlsX2VycjoKICAgICAgICBtc2cgKz0gZiIgfCBl" +
    "cnI9e3RhaWxfZXJyfSIKICAgIGlmIGxvZ3MgaXMgbm90IE5vbmU6CiAgICAgICAgbG9ncy5hcHBlbmQobXNnKQogICAgcmV0" +
    "dXJuIHByb2MucmV0dXJuY29kZQoKCmRlZiBzYW5pdGl6ZV9lbnYocm9vdF9kaXIsIGxvZ3MpOgogICAgZW52X3BhdGggPSBv" +
    "cy5wYXRoLmpvaW4ocm9vdF9kaXIsICIuZW52IikKICAgIGlmIG5vdCBvcy5wYXRoLmV4aXN0cyhlbnZfcGF0aCk6CiAgICAg" +
    "ICAgbG9ncy5hcHBlbmQoIltFTlZdIC5lbnYgbm90IGZvdW5kOyBza2lwcGVkIGNsZWFudXAuIikKICAgICAgICByZXR1cm4K" +
    "ICAgIHBsYWNlaG9sZGVycyA9ICgiWU9VUl9YX09BVVRIMl9VU0VSX1RPS0VOIiwgIllPVVJfTElOS0VESU5fQUNDRVNTX1RP" +
    "S0VOIiwgIllPVVJfTUVNQkVSX0lEIikKICAgIGxpbmVzID0gb3BlbihlbnZfcGF0aCwgInIiLCBlbmNvZGluZz0idXRmLTgi" +
    "LCBlcnJvcnM9Imlnbm9yZSIpLnJlYWQoKS5zcGxpdGxpbmVzKCkKICAgIGZpbHRlcmVkID0gW2xuIGZvciBsbiBpbiBsaW5l" +
    "cyBpZiBub3QgYW55KHAgaW4gbG4gZm9yIHAgaW4gcGxhY2Vob2xkZXJzKV0KICAgIHJlbW92ZWQgPSBsZW4obGluZXMpIC0g" +
    "bGVuKGZpbHRlcmVkKQogICAgaWYgcmVtb3ZlZCA+IDAgYW5kIGZpbHRlcmVkOgogICAgICAgIG9wZW4oZW52X3BhdGgsICJ3" +
    "IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iXG4iKS53cml0ZSgiXG4iLmpvaW4oZmlsdGVyZWQpICsgIlxuIikKICAg" +
    "IGNvbmZpZ3VyZWQgPSBbXQogICAgZm9yIGsgaW4gKCJTVFJJUEVfU0VDUkVUX0tFWSIsICJTVFJJUEVfV0VCSE9PS19TRUNS" +
    "RVQiLCAiWU9VVFVCRV9BUElfS0VZIiwgIlRFTEVHUkFNX0JPVF9UT0tFTiIpOgogICAgICAgIGlmIGFueShsbi5zdGFydHN3" +
    "aXRoKGsgKyAiPSIpIGFuZCBsZW4obG4uc3BsaXQoIj0iLCAxKVsxXS5zdHJpcCgpKSA+IDYgZm9yIGxuIGluIGZpbHRlcmVk" +
    "KToKICAgICAgICAgICAgY29uZmlndXJlZC5hcHBlbmQoaykKICAgIGxvZ3MuYXBwZW5kKGYiW0VOVl0gUmVtb3ZlZCB7cmVt" +
    "b3ZlZH0gcGxhY2Vob2xkZXIgbGluZShzKSB8IENvbmZpZ3VyZWQga2V5czogeycsICcuam9pbihjb25maWd1cmVkKSBvciAn" +
    "bm9uZSd9IikKCgpkZWYgcmVwYWlyX3Byb3Bvc2FsX2dlbihyb290X2RpciwgbG9ncyk6CiAgICBwcm9wX3B5ID0gb3MucGF0" +
    "aC5qb2luKHJvb3RfZGlyLCAiTW9kdWxlcyIsICJwcm9ub2RlX3Byb3Bvc2FsX2dlbi5weSIpCiAgICBpZiBub3Qgb3MucGF0" +
    "aC5leGlzdHMocHJvcF9weSk6CiAgICAgICAgbG9ncy5hcHBlbmQoIltQUk9QT1NBTF9HRU5dIE5vdCBmb3VuZDsgc2tpcHBl" +
    "ZC4iKQogICAgICAgIHJldHVybgogICAgcmF3ID0gb3Blbihwcm9wX3B5LCAiciIsIGVuY29kaW5nPSJ1dGYtOCIsIGVycm9y" +
    "cz0iaWdub3JlIikucmVhZCgpCiAgICBjbGVhbmVkID0gcmUuc3ViKHIiXlxzKmZyb20gZnBkZlwuZW51bXMgaW1wb3J0IFhQ" +
    "b3MsIFlQb3NccyojP1xzKm5vcWFccypccj9cbiIsICIiLCByYXcsIGZsYWdzPXJlLk0pCiAgICBjbGVhbmVkID0gY2xlYW5l" +
    "ZC5yZXBsYWNlKCJsbj1UcnVlIiwgIm5ld194PTEwLCBuZXdfeT0xMCIpCiAgICB0cnk6CiAgICAgICAgY29tcGlsZShjbGVh" +
    "bmVkLCBwcm9wX3B5LCAiZXhlYyIpCiAgICAgICAgb3Blbihwcm9wX3B5LCAidyIsIGVuY29kaW5nPSJ1dGYtOCIsIG5ld2xp" +
    "bmU9IlxuIikud3JpdGUoY2xlYW5lZCkKICAgICAgICBsb2dzLmFwcGVuZCgiW1BST1BPU0FMX0dFTl0gVmVyaWZpZWQgY2xl" +
    "YW4gc3ludGF4IGFuZCB1cGRhdGVkIGNlbGwgcG9zaXRpb25pbmcgYXJncy4iKQogICAgZXhjZXB0IFN5bnRheEVycm9yIGFz" +
    "IGV4YzoKICAgICAgICBsb2dzLmFwcGVuZChmIltQUk9QT1NBTF9HRU5dIFN5bnRheCBjaGVjayByZXBvcnRlZDoge2V4Y30i" +
    "KQoKCmRlZiBtaXJyb3JfY2FyZHNfYW5kX2J1aWxkX2Fzc2V0cyhyb290X2RpciwgbG9ncyk6CiAgICBzcmNfZGVjayA9IG9z" +
    "LnBhdGguam9pbihyb290X2RpciwgImFzc2V0cyIsICJ0YXJvdF9kZWNrIikKICAgIGRzdF9kZWNrID0gb3MucGF0aC5qb2lu" +
    "KHJvb3RfZGlyLCAic3RhdGljIiwgInRhcm90X2RlY2siKQogICAgb3MubWFrZWRpcnMoZHN0X2RlY2ssIGV4aXN0X29rPVRy" +
    "dWUpCiAgICBwbmdfZmlsZXMgPSBzb3J0ZWQoZ2xvYi5nbG9iKG9zLnBhdGguam9pbihzcmNfZGVjaywgIioucG5nIikpKQog" +
    "ICAgY29waWVkID0gMAogICAgZm9yIHNyYyBpbiBwbmdfZmlsZXM6CiAgICAgICAgc2h1dGlsLmNvcHkyKHNyYywgb3MucGF0" +
    "aC5qb2luKGRzdF9kZWNrLCBvcy5wYXRoLmJhc2VuYW1lKHNyYykpKQogICAgICAgIGNvcGllZCArPSAxCiAgICBsb2dzLmFw" +
    "cGVuZChmIltDQVJEU10gTWlycm9yZWQge2NvcGllZH0gUE5HIGFzc2V0KHMpIHRvIHN0YXRpYy90YXJvdF9kZWNrLiIpCgog" +
    "ICAgbWVyY2hfZGlyID0gb3MucGF0aC5qb2luKHJvb3RfZGlyLCAiZGVsaXZlcmFibGVzIiwgIm1lcmNoX3ByaW50X3JlYWR5" +
    "IikKICAgIGJyYW5kX2RpciA9IG9zLnBhdGguam9pbihyb290X2RpciwgImRlbGl2ZXJhYmxlcyIsICJ5b3V0dWJlX2JyYW5k" +
    "aW5nIikKICAgIGNmZ19kaXIgPSBvcy5wYXRoLmpvaW4ocm9vdF9kaXIsICJjb25maWciKQogICAgc3RhdGljX2RpciA9IG9z" +
    "LnBhdGguam9pbihyb290X2RpciwgInN0YXRpYyIpCiAgICBvcy5tYWtlZGlycyhtZXJjaF9kaXIsIGV4aXN0X29rPVRydWUp" +
    "CiAgICBvcy5tYWtlZGlycyhicmFuZF9kaXIsIGV4aXN0X29rPVRydWUpCiAgICBvcy5tYWtlZGlycyhjZmdfZGlyLCBleGlz" +
    "dF9vaz1UcnVlKQoKICAgIGlmIEhBU19QSUwgYW5kIHBuZ19maWxlczoKICAgICAgICBwcmltYXJ5ID0gSW1hZ2Uub3Blbihw" +
    "bmdfZmlsZXNbMF0pLmNvbnZlcnQoIlJHQkEiKQogICAgICAgIHNlY29uZGFyeSA9IEltYWdlLm9wZW4ocG5nX2ZpbGVzW21p" +
    "bigxLCBsZW4ocG5nX2ZpbGVzKSAtIDEpXSkuY29udmVydCgiUkdCQSIpCiAgICAgICAgdGVydGlhcnkgPSBJbWFnZS5vcGVu" +
    "KHBuZ19maWxlc1ttaW4oMiwgbGVuKHBuZ19maWxlcykgLSAxKV0pLmNvbnZlcnQoIlJHQkEiKQoKICAgICAgICAjIDEwMjR4" +
    "MTAyNCBjaGFubmVsIGF2YXRhcgogICAgICAgIGF2ID0gSW1hZ2UubmV3KCJSR0JBIiwgKDEwMjQsIDEwMjQpLCAoOCwgMTMs" +
    "IDI4LCAyNTUpKQogICAgICAgIHBfZml0ID0gSW1hZ2VFbmhhbmNlLlNoYXJwbmVzcyhwcmltYXJ5LnJlc2l6ZSgoNjQwLCA5" +
    "NjApLCBJbWFnZS5SZXNhbXBsaW5nLkxBTkNaT1MpKS5lbmhhbmNlKDEuMTUpCiAgICAgICAgYXYucGFzdGUocF9maXQsICgo" +
    "MTAyNCAtIDY0MCkgLy8gMiwgMzIpLCBwX2ZpdCkKICAgICAgICBkX2F2ID0gSW1hZ2VEcmF3LkRyYXcoYXYpCiAgICAgICAg" +
    "ZF9hdi5lbGxpcHNlKFsxOCwgMTgsIDEwMDYsIDEwMDZdLCBvdXRsaW5lPSgyMzQsIDE3OSwgOCwgMjMwKSwgd2lkdGg9MTAp" +
    "CiAgICAgICAgYXZfcGF0aCA9IG9zLnBhdGguam9pbihicmFuZF9kaXIsICJPcmFjbGVTeXN0ZW1zX0F2YXRhcl8xMDI0eDEw" +
    "MjQucG5nIikKICAgICAgICBhdi5jb252ZXJ0KCJSR0IiKS5zYXZlKGF2X3BhdGgsIHF1YWxpdHk9OTUpCgogICAgICAgICMg" +
    "MjU2MHgxNDQwIGNoYW5uZWwgYmFubmVyCiAgICAgICAgYm4gPSBJbWFnZS5uZXcoIlJHQkEiLCAoMjU2MCwgMTQ0MCksICg4" +
    "LCAxMywgMjgsIDI1NSkpCiAgICAgICAgZF9ibiA9IEltYWdlRHJhdy5EcmF3KGJuKQogICAgICAgIGZvciBpZHgsIChpbSwg" +
    "Y3gpIGluIGVudW1lcmF0ZShbKHNlY29uZGFyeSwgODgwKSwgKHByaW1hcnksIDEyODApLCAodGVydGlhcnksIDE2ODApXSk6" +
    "CiAgICAgICAgICAgIGNfZml0ID0gSW1hZ2VFbmhhbmNlLlNoYXJwbmVzcyhpbS5yZXNpemUoKDI2MCwgMzkwKSwgSW1hZ2Uu" +
    "UmVzYW1wbGluZy5MQU5DWk9TKSkuZW5oYW5jZSgxLjE1KQogICAgICAgICAgICBibi5wYXN0ZShjX2ZpdCwgKGN4IC0gMTMw" +
    "LCA1MjUpLCBjX2ZpdCkKICAgICAgICAgICAgZF9ibi5yZWN0YW5nbGUoW2N4IC0gMTMyLCA1MjMsIGN4ICsgMTMyLCA5MTdd" +
    "LCBvdXRsaW5lPSgyMzQsIDE3OSwgOCwgMjIwKSwgd2lkdGg9MykKICAgICAgICBkX2JuLnRleHQoKDEyODAsIDQ1NSksICJP" +
    "UkFDTEUgU1lTVEVNUyAvLyA0RCAmIDVEIENPTExFQ1RJVkUiLCBmaWxsPSgyNTAsIDIwNCwgMjEsIDI1NSksIGZvbnQ9bG9h" +
    "ZF9mb250KDU2KSwgYW5jaG9yPSJtbSIpCiAgICAgICAgZF9ibi50ZXh0KCgxMjgwLCA5NjUpLCAiREFJTFkgU0hPUlRTICB8" +
    "ICBGVUxMIFJFQURJTkdTICB8ICBTVE9SRSAmIEFVVE9NQVRJT04iLCBmaWxsPSgxODYsIDIzMCwgMjUzLCAyNTUpLCBmb250" +
    "PWxvYWRfZm9udCgyOCksIGFuY2hvcj0ibW0iKQogICAgICAgIGJuX3BhdGggPSBvcy5wYXRoLmpvaW4oYnJhbmRfZGlyLCAi" +
    "T3JhY2xlU3lzdGVtc19CYW5uZXJfMjU2MHgxNDQwLnBuZyIpCiAgICAgICAgYm4uY29udmVydCgiUkdCIikuc2F2ZShibl9w" +
    "YXRoLCBxdWFsaXR5PTk1KQoKICAgICAgICAjIDMwMC1EUEkgcHJpbnQtcmVhZHkgbWVyY2ggZmlsZXMKICAgICAgICBzcGVj" +
    "cyA9IFsKICAgICAgICAgICAgKHByaW1hcnksICJPUkNfVEVFX1ByaW1hcnlfMzYwMHg0ODAwXzMwMERQSS5wbmciLCAoMzYw" +
    "MCwgNDgwMCksICJPUkFDTEUgU1lTVEVNUyAvLyA0RCBDT0xMRUNUSVZFIiksCiAgICAgICAgICAgICh0ZXJ0aWFyeSwgIk9S" +
    "Q19NVUdfV3JhcF8yNDc1eDExNTVfMzAwRFBJLnBuZyIsICgyNDc1LCAxMTU1KSwgIk9SQUNMRSBTWVNURU1TIExMQyIpLAog" +
    "ICAgICAgIF0KICAgICAgICBmb3IgaW0sIGZuYW1lLCBzeiwgbGFiZWwgaW4gc3BlY3M6CiAgICAgICAgICAgIGN2ID0gSW1h" +
    "Z2UubmV3KCJSR0JBIiwgc3osICgwLCAwLCAwLCAwKSkKICAgICAgICAgICAgZF9jdiA9IEltYWdlRHJhdy5EcmF3KGN2KQog" +
    "ICAgICAgICAgICB3LCBoID0gc3oKICAgICAgICAgICAgaWYgdyA+IGg6CiAgICAgICAgICAgICAgICBwdyA9IGludChoICog" +
    "MC42NSkKICAgICAgICAgICAgICAgIHBmID0gaW0ucmVzaXplKChwdywgaCAtIDEyMCksIEltYWdlLlJlc2FtcGxpbmcuTEFO" +
    "Q1pPUykKICAgICAgICAgICAgICAgIGN2LnBhc3RlKHBmLCAoMTEwLCA2MCksIHBmKQogICAgICAgICAgICAgICAgY3YucGFz" +
    "dGUocGYsICh3IC0gcHcgLSAxMTAsIDYwKSwgcGYpCiAgICAgICAgICAgICAgICBkX2N2LnRleHQoKHcgLy8gMiwgaCAvLyAy" +
    "KSwgbGFiZWwsIGZpbGw9KDI1MCwgMjA0LCAyMSwgMjU1KSwgZm9udD1sb2FkX2ZvbnQoNjApLCBhbmNob3I9Im1tIikKICAg" +
    "ICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIHBmID0gaW0ucmVzaXplKCgyNTAwLCAzNzUwKSwgSW1hZ2UuUmVzYW1w" +
    "bGluZy5MQU5DWk9TKQogICAgICAgICAgICAgICAgY3YucGFzdGUocGYsICgodyAtIDI1MDApIC8vIDIsIDI0MCksIHBmKQog" +
    "ICAgICAgICAgICAgICAgZF9jdi50ZXh0KCh3IC8vIDIsIDQzMjApLCBsYWJlbCwgZmlsbD0oMjUwLCAyMDQsIDIxLCAyNTUp" +
    "LCBmb250PWxvYWRfZm9udCg5NiksIGFuY2hvcj0ibW0iKQogICAgICAgICAgICBjdi5zYXZlKG9zLnBhdGguam9pbihtZXJj" +
    "aF9kaXIsIGZuYW1lKSwgZHBpPSgzMDAsIDMwMCkpCgogICAgICAgIGxvZ3MuYXBwZW5kKCJbQVNTRVRTXSBHZW5lcmF0ZWQg" +
    "MTAyNHgxMDI0IGF2YXRhciwgMjU2MHgxNDQwIGJhbm5lciwgYW5kIDMwMC1EUEkgbWVyY2ggZmlsZXMuIikKICAgIGVsc2U6" +
    "CiAgICAgICAgbG9ncy5hcHBlbmQoIltBU1NFVFNdIFNraXBwZWQgaW1hZ2Ugc3ludGhlc2lzIChQaWxsb3cgdW5hdmFpbGFi" +
    "bGUgb3Igbm8gUE5HcyBpbiBhc3NldHMvdGFyb3RfZGVjaykuIikKCiAgICBjYXRhbG9nID0gewogICAgICAgICJ1cGRhdGVk" +
    "X3V0YyI6IHV0Y19ub3dfaXNvKCksCiAgICAgICAgImJyYW5kIjogIk9yYWNsZSBTeXN0ZW1zIExMQyIsCiAgICAgICAgInNr" +
    "dXMiOiBbCiAgICAgICAgICAgIHsic2t1IjogIk9SQy1URUUtU09GVCIsICJuYW1lIjogIjREIFNvZnRzdHlsZSBVbmlzZXgg" +
    "VGVlIiwgImJhc2VfY29zdF91c2QiOiA1LjE0LCAicmV0YWlsX3VzZCI6IDM0Ljk5LCAidXJsIjogImh0dHBzOi8vd3d3LnZp" +
    "c3RhcHJpbnQuY29tL2Nsb3RoaW5nLWJhZ3MvdC1zaGlydHMvZ2lsZGFuLXItc29mdHN0eWxlLXItdW5pc2V4LXQtc2hpcnQi" +
    "fSwKICAgICAgICAgICAgeyJza3UiOiAiT1JDLVRFRS1QUkVNIiwgIm5hbWUiOiAiQmVsbGErQ2FudmFzIFVsdHJhLVNvZnQg" +
    "VGVlIiwgImJhc2VfY29zdF91c2QiOiA4LjUzLCAicmV0YWlsX3VzZCI6IDM5Ljk5LCAidXJsIjogImh0dHBzOi8vd3d3LnZp" +
    "c3RhcHJpbnQuY29tL2Nsb3RoaW5nLWJhZ3MvdC1zaGlydHMvYmVsbGEtY2FudmFzLXItdWx0cmEtc29mdC1qZXJzZXktdW5p" +
    "c2V4LXQtc2hpcnQifSwKICAgICAgICAgICAgeyJza3UiOiAiT1JDLU1VRy0xMVciLCAibmFtZSI6ICIxMW96IEN1c3RvbSBD" +
    "ZXJhbWljIE11ZyIsICJiYXNlX2Nvc3RfdXNkIjogMi41MSwgInJldGFpbF91c2QiOiAxOS45OSwgInVybCI6ICJodHRwczov" +
    "L3d3dy52aXN0YXByaW50LmNvbS9waG90by1naWZ0cy9wZXJzb25hbGl6ZWQtbXVncyJ9LAogICAgICAgICAgICB7InNrdSI6" +
    "ICJPUkMtTVVHLTExQiIsICJuYW1lIjogIjExb3ogVHJhZGl0aW9uYWwgQmxhY2sgTXVnIiwgImJhc2VfY29zdF91c2QiOiA0" +
    "LjIwLCAicmV0YWlsX3VzZCI6IDI0Ljk5LCAidXJsIjogImh0dHBzOi8vd3d3LnZpc3RhcHJpbnQuY29tL3Byb21vdGlvbmFs" +
    "LXByb2R1Y3RzL2RyaW5rd2FyZS9tdWdzLzExLW96LXRyYWRpdGlvbmFsLWNlcmFtaWMtY29mZmVlLW11Z3MifSwKICAgICAg" +
    "ICBdLAogICAgfQogICAganNvbi5kdW1wKGNhdGFsb2csIG9wZW4ob3MucGF0aC5qb2luKGNmZ19kaXIsICJtZXJjaF9jYXRh" +
    "bG9nLmpzb24iKSwgInciLCBlbmNvZGluZz0idXRmLTgiKSwgaW5kZW50PTIpCgogICAgY2FyZHNfaHRtbCA9ICIiLmpvaW4o" +
    "CiAgICAgICAgZiI8ZGl2IHN0eWxlPSdib3JkZXI6MXB4IHNvbGlkICMzMzQxNTU7Ym9yZGVyLXJhZGl1czoxMHB4O3BhZGRp" +
    "bmc6MTRweDtiYWNrZ3JvdW5kOiMwZjE3MmE7Jz4iCiAgICAgICAgZiI8ZGl2IHN0eWxlPSdjb2xvcjojZmFjYzE1O2ZvbnQt" +
    "d2VpZ2h0OjcwMDtmb250LXNpemU6MThweDsnPiR7c1sncmV0YWlsX3VzZCddOi4yZn08L2Rpdj4iCiAgICAgICAgZiI8ZGl2" +
    "IHN0eWxlPSdjb2xvcjojZjhmYWZjO2ZvbnQtd2VpZ2h0OjYwMDttYXJnaW46NHB4IDA7Jz57c1snbmFtZSddfTwvZGl2PiIK" +
    "ICAgICAgICBmIjxkaXYgc3R5bGU9J2NvbG9yOiM5NGEzYjg7Zm9udC1zaXplOjEycHg7bWFyZ2luLWJvdHRvbToxMHB4Oyc+" +
    "U0tVOiB7c1snc2t1J119IHwgQmFzZTogJHtzWydiYXNlX2Nvc3RfdXNkJ106LjJmfTwvZGl2PiIKICAgICAgICBmIjxhIGhy" +
    "ZWY9J3tzWyd1cmwnXX0nIHRhcmdldD0nX2JsYW5rJyBzdHlsZT0nY29sb3I6IzM4YmRmODtmb250LXNpemU6MTJweDt0ZXh0" +
    "LWRlY29yYXRpb246bm9uZTsnPlZpZXcgUHJvZHVjdCBvbiBWaXN0YVByaW50PC9hPjwvZGl2PiIKICAgICAgICBmb3IgcyBp" +
    "biBjYXRhbG9nWyJza3VzIl0KICAgICkKICAgIHNob3djYXNlX2h0bWwgPSAoCiAgICAgICAgIjwhRE9DVFlQRSBodG1sPjxo" +
    "dG1sPjxoZWFkPjxtZXRhIGNoYXJzZXQ9J3V0Zi04Jz48dGl0bGU+T3JhY2xlIFN5c3RlbXMgTWVyY2g8L3RpdGxlPjwvaGVh" +
    "ZD4iCiAgICAgICAgIjxib2R5IHN0eWxlPSdiYWNrZ3JvdW5kOiMwMjA2MTc7Y29sb3I6I2UyZThmMDtmb250LWZhbWlseTpT" +
    "ZWdvZSBVSSxzYW5zLXNlcmlmO3BhZGRpbmc6MjRweDsnPiIKICAgICAgICAiPGgxIHN0eWxlPSdjb2xvcjojZmFjYzE1O21h" +
    "cmdpbi1ib3R0b206NnB4Oyc+T3JhY2xlIFN5c3RlbXMgTExDIC0gTWVyY2ggU2hvd2Nhc2U8L2gxPiIKICAgICAgICAiPHAg" +
    "c3R5bGU9J2NvbG9yOiM5NGEzYjg7bWFyZ2luLXRvcDowOyc+UHJpbnQtcmVhZHkgMzAwLURQSSBkZXNpZ25zIHByZXBhcmVk" +
    "IGZvciBmdWxmaWxsbWVudC48L3A+IgogICAgICAgIGYiPGRpdiBzdHlsZT0nZGlzcGxheTpncmlkO2dyaWQtdGVtcGxhdGUt" +
    "Y29sdW1uczpyZXBlYXQoYXV0by1maXQsbWlubWF4KDIyMHB4LDFmcikpO2dhcDoxNHB4Oyc+e2NhcmRzX2h0bWx9PC9kaXY+" +
    "IgogICAgICAgICI8L2JvZHk+PC9odG1sPiIKICAgICkKICAgIG9wZW4ob3MucGF0aC5qb2luKHN0YXRpY19kaXIsICJtZXJj" +
    "aF9zaG93Y2FzZS5odG1sIiksICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iXG4iKS53cml0ZShzaG93Y2FzZV9o" +
    "dG1sKQogICAgbG9ncy5hcHBlbmQoIltNRVJDSF0gV3JvdGUgY29uZmlnL21lcmNoX2NhdGFsb2cuanNvbiBhbmQgc3RhdGlj" +
    "L21lcmNoX3Nob3djYXNlLmh0bWwuIikKCgpkZWYgc2VsZl9yZXBsaWNhdGVfc25hcHNob3Qocm9vdF9kaXIsIGxvZ3MpOgog" +
    "ICAgc25hcF9yb290ID0gb3MucGF0aC5qb2luKHJvb3RfZGlyLCAiYmFja3VwcyIsICJzZWxmX3JlcGxpY2F0aW9uIikKICAg" +
    "IG9zLm1ha2VkaXJzKHNuYXBfcm9vdCwgZXhpc3Rfb2s9VHJ1ZSkKICAgIHN0YW1wID0gZHQuZGF0ZXRpbWUubm93KCkuc3Ry" +
    "ZnRpbWUoIiVZJW0lZF8lSCVNJVMiKQogICAgc25hcF9kaXIgPSBvcy5wYXRoLmpvaW4oc25hcF9yb290LCBmInNuYXBzaG90" +
    "X3tzdGFtcH0iKQogICAgb3MubWFrZWRpcnMoc25hcF9kaXIsIGV4aXN0X29rPVRydWUpCiAgICBtYW5pZmVzdCA9IHsiY3Jl" +
    "YXRlZF9sb2NhbCI6IGxvY2FsX25vd19zdHIoKSwgImNyZWF0ZWRfdXRjIjogdXRjX25vd19pc28oKSwgImZpbGVzIjogW119" +
    "CiAgICBmb3IgcmVsIGluICgiLmVudiIsICJjb25maWcvbWVyY2hfY2F0YWxvZy5qc29uIiwgImNvbmZpZy9wdWJsaWNfdXJs" +
    "LnR4dCIsICJkYXRhL2IyYl9wcm9zcGVjdHNfdmVyaWZpZWQuY3N2Iik6CiAgICAgICAgc3JjID0gb3MucGF0aC5qb2luKHJv" +
    "b3RfZGlyLCByZWwpCiAgICAgICAgaWYgb3MucGF0aC5leGlzdHMoc3JjKToKICAgICAgICAgICAgZHN0X25hbWUgPSByZWwu" +
    "cmVwbGFjZSgiLyIsICJfIikucmVwbGFjZSgiXFwiLCAiXyIpCiAgICAgICAgICAgIGRzdCA9IG9zLnBhdGguam9pbihzbmFw" +
    "X2RpciwgZHN0X25hbWUpCiAgICAgICAgICAgIHNodXRpbC5jb3B5MihzcmMsIGRzdCkKICAgICAgICAgICAgaCA9IGhhc2hs" +
    "aWIuc2hhMjU2KG9wZW4oZHN0LCAicmIiKS5yZWFkKCkpLmhleGRpZ2VzdCgpWzoxNl0KICAgICAgICAgICAgbWFuaWZlc3Rb" +
    "ImZpbGVzIl0uYXBwZW5kKHsic291cmNlIjogcmVsLCAiYmFja3VwIjogZHN0X25hbWUsICJzaGEyNTZfMTYiOiBofSkKICAg" +
    "IGpzb24uZHVtcChtYW5pZmVzdCwgb3Blbihvcy5wYXRoLmpvaW4oc25hcF9kaXIsICJtYW5pZmVzdC5qc29uIiksICJ3Iiwg" +
    "ZW5jb2Rpbmc9InV0Zi04IiksIGluZGVudD0yKQogICAgIyBLZWVwIG5ld2VzdCA1IHNuYXBzaG90cyBzbyBkaXNrIHVzYWdl" +
    "IHN0YXlzIGxlYW4KICAgIHNuYXBzID0gc29ydGVkKGdsb2IuZ2xvYihvcy5wYXRoLmpvaW4oc25hcF9yb290LCAic25hcHNo" +
    "b3RfKiIpKSkKICAgIGZvciBvbGRfcyBpbiBzbmFwc1s6LTVdOgogICAgICAgIHNodXRpbC5ybXRyZWUob2xkX3MsIGlnbm9y" +
    "ZV9lcnJvcnM9VHJ1ZSkKICAgIGxvZ3MuYXBwZW5kKGYiW1NFTEYtUkVQTElDQVRFXSBTYXZlZCB7bGVuKG1hbmlmZXN0Wydm" +
    "aWxlcyddKX0gY3JpdGljYWwgZmlsZXMgdG8ge29zLnBhdGguYmFzZW5hbWUoc25hcF9kaXIpfSAocmV0YWluaW5nIGxhc3Qg" +
    "NSkuIikKCgpkZWYgcHJvYmVfc2VydmljZXMocm9vdF9kaXIsIGxvZ3MpOgogICAgIyBDaGVjayBsb2NhbCBQb3J0IDgwMDAg" +
    "ZW5kcG9pbnRzCiAgICBmb3IgZXAgaW4gKCIvc3RvcmUiLCAiL2FwaS9leGVjLXRlbGVtZXRyeSIsICIvYXBpL2xpdmUtcHVs" +
    "c2UiKToKICAgICAgICBjb2RlID0gMAogICAgICAgIHRyeToKICAgICAgICAgICAgd2l0aCB1cmxsaWIucmVxdWVzdC51cmxv" +
    "cGVuKCJodHRwOi8vMTI3LjAuMC4xOjgwMDAiICsgZXAsIHRpbWVvdXQ9MykgYXMgcmVzcDoKICAgICAgICAgICAgICAgIGNv" +
    "ZGUgPSByZXNwLmdldGNvZGUoKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIGNvZGUgPSAwCiAgICAg" +
    "ICAgbG9ncy5hcHBlbmQoZiJbUFJPQkUgTE9DQUxdIGh0dHA6Ly8xMjcuMC4wLjE6ODAwMHtlcH0gLT4gSFRUUCB7Y29kZX0i" +
    "KQoKICAgICMgQ2hlY2sgT2xsYW1hIGxvY2FsIGVuZHBvaW50IGlmIHJlYWNoYWJsZQogICAgb2xsYW1hX3N0YXR1cyA9ICJ1" +
    "bnJlYWNoYWJsZSIKICAgIHRyeToKICAgICAgICB3aXRoIHVybGxpYi5yZXF1ZXN0LnVybG9wZW4oImh0dHA6Ly8xMjcuMC4w" +
    "LjE6MTE0MzQvYXBpL3RhZ3MiLCB0aW1lb3V0PTIpIGFzIHJlc3A6CiAgICAgICAgICAgIGlmIHJlc3AuZ2V0Y29kZSgpID09" +
    "IDIwMDoKICAgICAgICAgICAgICAgIGRhdGEgPSBqc29uLmxvYWRzKHJlc3AucmVhZCgpLmRlY29kZSgidXRmLTgiLCBlcnJv" +
    "cnM9Imlnbm9yZSIpKQogICAgICAgICAgICAgICAgbW9kZWxzID0gW20uZ2V0KCJuYW1lIiwgIiIpIGZvciBtIGluIChkYXRh" +
    "LmdldCgibW9kZWxzIikgb3IgW10pXVs6NV0KICAgICAgICAgICAgICAgIG9sbGFtYV9zdGF0dXMgPSBmIm9ubGluZSAoeycs" +
    "ICcuam9pbihtb2RlbHMpIG9yICcwIG1vZGVscyd9KSIKICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgb2xsYW1hX3N0" +
    "YXR1cyA9ICJvZmZsaW5lL25vdCBydW5uaW5nIgogICAgbG9ncy5hcHBlbmQoZiJbUFJPQkUgT0xMQU1BXSBodHRwOi8vMTI3" +
    "LjAuMC4xOjExNDM0IC0+IHtvbGxhbWFfc3RhdHVzfSIpCgogICAgIyBDaGVjayBhY3RpdmUgdHVubmVsIFVSTCBpZiBwcmVz" +
    "ZW50CiAgICBwdWJfZmlsZSA9IG9zLnBhdGguam9pbihyb290X2RpciwgImNvbmZpZyIsICJwdWJsaWNfdXJsLnR4dCIpCiAg" +
    "ICBpZiBvcy5wYXRoLmV4aXN0cyhwdWJfZmlsZSk6CiAgICAgICAgcHVybCA9IG9wZW4ocHViX2ZpbGUsICJyIiwgZW5jb2Rp" +
    "bmc9InV0Zi04IiwgZXJyb3JzPSJpZ25vcmUiKS5yZWFkKCkuc3RyaXAoKQogICAgICAgIGlmIHB1cmwuc3RhcnRzd2l0aCgi" +
    "aHR0cCIpOgogICAgICAgICAgICB0Y29kZSA9IDAKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgd2l0aCB1cmxs" +
    "aWIucmVxdWVzdC51cmxvcGVuKHB1cmwucnN0cmlwKCIvIikgKyAiL3N0b3JlIiwgdGltZW91dD01KSBhcyByZXNwOgogICAg" +
    "ICAgICAgICAgICAgICAgIHRjb2RlID0gcmVzcC5nZXRjb2RlKCkKICAgICAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAg" +
    "ICAgICAgICAgICAgIHRjb2RlID0gMAogICAgICAgICAgICBsb2dzLmFwcGVuZChmIltQUk9CRSBUVU5ORUxdIHtwdXJsfS9z" +
    "dG9yZSAtPiBIVFRQIHt0Y29kZX0iKQoKCmRlZiBtYWluKCk6CiAgICBhcCA9IGFyZ3BhcnNlLkFyZ3VtZW50UGFyc2VyKCkK" +
    "ICAgIGFwLmFkZF9hcmd1bWVudCgiLS1yb290IiwgZGVmYXVsdD1yIkM6XFVzZXJzXHRvb21lXERlc2t0b3BcU292ZXJlaWdu" +
    "Q29yZSIpCiAgICBhcC5hZGRfYXJndW1lbnQoIi0tc2tpcC1iMmIiLCBhY3Rpb249InN0b3JlX3RydWUiKQogICAgYXAuYWRk" +
    "X2FyZ3VtZW50KCItLWVtYWlsLWNhcCIsIHR5cGU9aW50LCBkZWZhdWx0PTEwKQogICAgYXJncyA9IGFwLnBhcnNlX2FyZ3Mo" +
    "KQoKICAgIHJvb3RfZGlyID0gYXJncy5yb290CiAgICBvcy5tYWtlZGlycyhyb290X2RpciwgZXhpc3Rfb2s9VHJ1ZSkKICAg" +
    "IG9zLmNoZGlyKHJvb3RfZGlyKQogICAgcmVwX2RpciA9IG9zLnBhdGguam9pbihyb290X2RpciwgInJlcG9ydHMiKQogICAg" +
    "b3MubWFrZWRpcnMocmVwX2RpciwgZXhpc3Rfb2s9VHJ1ZSkKICAgIGxvZ3MgPSBbZiJbU1RBUlRdIE9yYWNsZSBTeXN0ZW1z" +
    "IExMQyBPbmUtQ2xpY2sgTWFzdGVyIEVuZ2luZSBAIHtsb2NhbF9ub3dfc3RyKCl9Il0KCiAgICBzYW5pdGl6ZV9lbnYocm9v" +
    "dF9kaXIsIGxvZ3MpCiAgICByZXBhaXJfcHJvcG9zYWxfZ2VuKHJvb3RfZGlyLCBsb2dzKQogICAgbWlycm9yX2NhcmRzX2Fu" +
    "ZF9idWlsZF9hc3NldHMocm9vdF9kaXIsIGxvZ3MpCgogICAgIyBSdW4gWW91VHViZSB2YXVsdCB1cGxvYWRlciB3aXRoIHZh" +
    "bGlkIC0tbW9kZSBmbGFnIGlmIHNjcmlwdCBleGlzdHMKICAgIHB1Yl9zY3JpcHQgPSBvcy5wYXRoLmpvaW4ocm9vdF9kaXIs" +
    "ICJNb2R1bGVzIiwgImF1dG9fcHVibGlzaF92YXVsdF9xdWV1ZS5weSIpCiAgICBpZiBvcy5wYXRoLmV4aXN0cyhwdWJfc2Ny" +
    "aXB0KToKICAgICAgICBydW5fbW9kdWxlKHJvb3RfZGlyLCAiTW9kdWxlcy9hdXRvX3B1Ymxpc2hfdmF1bHRfcXVldWUucHki" +
    "LCBbIi0tbW9kZSIsICJzaG9ydCIsICItLWNvdW50IiwgIjIiXSwgbG9ncykKICAgICAgICBydW5fbW9kdWxlKHJvb3RfZGly" +
    "LCAiTW9kdWxlcy9hdXRvX3B1Ymxpc2hfdmF1bHRfcXVldWUucHkiLCBbIi0tbW9kZSIsICJmdWxsIiwgIi0tY291bnQiLCAi" +
    "MSJdLCBsb2dzKQogICAgZWxzZToKICAgICAgICBsb2dzLmFwcGVuZCgiW1NLSVBdIE1vZHVsZXMvYXV0b19wdWJsaXNoX3Zh" +
    "dWx0X3F1ZXVlLnB5IG5vdCBwcmVzZW50LiIpCgogICAgIyBSdW4gQ1JNLCBwcm9wb3NhbCBidWlsZGVyLCBvdXRyZWFjaCwg" +
    "cmVwbHkgbW9uaXRvciwgVUNCMSBzd2FybSwgYW5kIHZlbG9jaXR5IG1vZHVsZXMgd2hlbiBwcmVzZW50CiAgICBydW5fbW9k" +
    "dWxlKHJvb3RfZGlyLCAiTW9kdWxlcy9maXhfY3JtX2RlZHVwZS5weSIsIE5vbmUsIGxvZ3MpCiAgICBydW5fbW9kdWxlKHJv" +
    "b3RfZGlyLCAiTW9kdWxlcy9wcm9ub2RlX3Byb3Bvc2FsX2dlbi5weSIsIE5vbmUsIGxvZ3MpCiAgICBpZiBub3QgYXJncy5z" +
    "a2lwX2IyYjoKICAgICAgICBjc3ZfcCA9IG9zLnBhdGguam9pbihyb290X2RpciwgImRhdGEiLCAiYjJiX3Byb3NwZWN0c192" +
    "ZXJpZmllZC5jc3YiKQogICAgICAgIGlmIG9zLnBhdGguZXhpc3RzKGNzdl9wKToKICAgICAgICAgICAgcnVuX21vZHVsZShy" +
    "b290X2RpciwgIk1vZHVsZXMvYjJiX2NsaWVudF9hY3F1aXNpdGlvbl9lbmdpbmUucHkiLCBbIi0tY3N2IiwgY3N2X3AsICIt" +
    "LWxpdmUiLCAiLS1jYXAiLCBzdHIoYXJncy5lbWFpbF9jYXApXSwgbG9ncykKICAgICAgICBlbHNlOgogICAgICAgICAgICBs" +
    "b2dzLmFwcGVuZCgiW1NLSVBdIGRhdGEvYjJiX3Byb3NwZWN0c192ZXJpZmllZC5jc3Ygbm90IGZvdW5kLiIpCiAgICBydW5f" +
    "bW9kdWxlKHJvb3RfZGlyLCAiTW9kdWxlcy9iMmJfcmVwbHlfbW9uaXRvci5weSIsIE5vbmUsIGxvZ3MpCiAgICBydW5fbW9k" +
    "dWxlKHJvb3RfZGlyLCAiTW9kdWxlcy9hdXRvbm9tb3VzX2xlYXJuaW5nX3N3YXJtLnB5IiwgTm9uZSwgbG9ncykKICAgIHJ1" +
    "bl9tb2R1bGUocm9vdF9kaXIsICJNb2R1bGVzL3JldmVudWVfdmVsb2NpdHlfZW5naW5lLnB5IiwgTm9uZSwgbG9ncykKCiAg" +
    "ICBwcm9iZV9zZXJ2aWNlcyhyb290X2RpciwgbG9ncykKICAgIHNlbGZfcmVwbGljYXRlX3NuYXBzaG90KHJvb3RfZGlyLCBs" +
    "b2dzKQoKICAgICMgQWxzbyBzdW1tYXJpemUgQ1JNIGNvdW50cyBpZiBTUUxpdGUgREIgZXhpc3RzCiAgICBjcm1fZGIgPSBv" +
    "cy5wYXRoLmpvaW4ocm9vdF9kaXIsICJkYXRhIiwgInByb25vZGVfY3JtLmRiIikKICAgIGlmIG9zLnBhdGguZXhpc3RzKGNy" +
    "bV9kYik6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBjb25uID0gc3FsaXRlMy5jb25uZWN0KGNybV9kYikKICAgICAgICAg" +
    "ICAgY3VyID0gY29ubi5jdXJzb3IoKQogICAgICAgICAgICB0YWJsZXMgPSBbclswXSBmb3IgciBpbiBjdXIuZXhlY3V0ZSgi" +
    "U0VMRUNUIG5hbWUgRlJPTSBzcWxpdGVfbWFzdGVyIFdIRVJFIHR5cGU9J3RhYmxlJyIpLmZldGNoYWxsKCldCiAgICAgICAg" +
    "ICAgIGxvZ3MuYXBwZW5kKGYiW0NSTSBEQl0gVGFibGVzIGluIHByb25vZGVfY3JtLmRiOiB7JywgJy5qb2luKHRhYmxlcykg" +
    "b3IgJ25vbmUnfSIpCiAgICAgICAgICAgIGNvbm4uY2xvc2UoKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZXhjOgog" +
    "ICAgICAgICAgICBsb2dzLmFwcGVuZChmIltDUk0gREJdIFJlYWQgbm90ZToge2V4Y30iKQoKICAgIHJlcG9ydF9wYXRoID0g" +
    "b3MucGF0aC5qb2luKHJlcF9kaXIsICJPbmVfQ2xpY2tfTWFzdGVyX1JlcG9ydC5tZCIpCiAgICBtZF9saW5lcyA9IFsKICAg" +
    "ICAgICAiIyBPcmFjbGUgU3lzdGVtcyBMTEMg4oCUIE9uZS1DbGljayBNYXN0ZXIgQXV0b21hdGlvbiBSZXBvcnQiLAogICAg" +
    "ICAgIGYiR2VuZXJhdGVkOiB7bG9jYWxfbm93X3N0cigpfSAoe3V0Y19ub3dfaXNvKCl9KSIsCiAgICAgICAgIiIsCiAgICAg" +
    "ICAgIiMjIEV4ZWN1dGlvbiBMb2ciLAogICAgICAgICIiLAogICAgXSArIFtmIi0ge2VudHJ5fSIgZm9yIGVudHJ5IGluIGxv" +
    "Z3NdCiAgICBvcGVuKHJlcG9ydF9wYXRoLCAidyIsIGVuY29kaW5nPSJ1dGYtOCIsIG5ld2xpbmU9IlxuIikud3JpdGUoIlxu" +
    "Ii5qb2luKG1kX2xpbmVzKSArICJcbiIpCiAgICBwcmludChmIltET05FXSBSZXBvcnQgd3JpdHRlbiB0byB7cmVwb3J0X3Bh" +
    "dGh9IikKCgppZiBfX25hbWVfXyA9PSAiX19tYWluX18iOgogICAgbWFpbigpCg=="
$engineFile = Join-Path $ModDir 'one_click_sovereign_engine.py'
[System.IO.File]::WriteAllBytes($engineFile, [System.Convert]::FromBase64String($b64Engine))

$pyArgs = @($engineFile, '--root', $Root, '--email-cap', $EmailCap)
if ($SkipB2B) { $pyArgs += '--skip-b2b' }
python @pyArgs

if (-not $SkipScheduledTask) {
    try {
        $taskName = 'OracleSystems_OneClick_Autopilot'
        $tr = 'powershell.exe'
        $argStr = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $PSCommandPath + '" -SkipScheduledTask -EmailCap ' + $EmailCap)
        $act = New-ScheduledTaskAction -Execute $tr -Argument $argStr
        $trig = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(15) -RepetitionInterval (New-TimeSpan -Hours $RepeatHours)
        $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
        Register-ScheduledTask -TaskName $taskName -Action $act -Trigger $trig -Settings $set -Force | Out-Null
        Write-Host ('[TASK] Registered recurring task ' + $taskName + ' every ' + $RepeatHours + 'h.')
    } catch {
        Write-Host ('[TASK NOTE] Scheduled task setup skipped: ' + $_.Exception.Message)
    }
}

if (Get-Command rclone -ErrorAction SilentlyContinue) {
    try {
        rclone copy $RepDir 'gdrive:Oracle_Audit_2026/reports' --update --bind 0.0.0.0 | Out-Null
        Write-Host '[SYNC] Copied reports to Google Drive.'
    } catch {
        Write-Host ('[SYNC NOTE] Google Drive sync skipped: ' + $_.Exception.Message)
    }
}

if (Get-Command git -ErrorAction SilentlyContinue) {
    try {
        git add -- 'Modules/one_click_sovereign_engine.py' 'Modules/pronode_proposal_gen.py' 'config/merch_catalog.json' 'static/merch_showcase.html' 'reports/One_Click_Master_Report.md'
        $staged = git diff --cached --name-only
        if ($staged) {
            git commit -m 'One-click master engine: self-repair, merch/branding assets, snapshot backup & autopilot task'
            $branch = (git rev-parse --abbrev-ref HEAD).Trim()
            git push -u origin $branch
        }
    } catch {
        Write-Host ('[GIT NOTE] Git sync skipped: ' + $_.Exception.Message)
    }
}

$pubKey = Join-Path $env:USERPROFILE '.ssh\id_ed25519.pub'
if (Test-Path $pubKey) {
    Set-Clipboard -Value ((Get-Content $pubKey -Raw).Trim())
    Write-Host '[SSH] Copied public SSH key to clipboard.'
}
Write-Host ('[COMPLETE] Review ' + (Join-Path $RepDir 'One_Click_Master_Report.md'))
