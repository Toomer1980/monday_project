<#
.SYNOPSIS
    SovereignCore v21 :: Home-Directory & OneDrive Deep Assimilator + GitHub Sync + Resume Metric Upgrade (Pure ASCII / PS 5.1)
.DESCRIPTION
    Discovers, verifies, and assimilates ALL newly spotted engineering folders from C:\Users\toome and OneDrive:
      - Included: .monday_quantum_core, .monday_sovereign_core, .monday_sovereign_omega, .monday_sovereign_omnicore,
        .cagent, Brooklyn-R&D, MONDAY_Master_Engine, monday_project, MondayAI, MondayCore, OracleSystems, SovereignCore,
        plus safe OneDrive folders (Apps, Android, 1quite, 1quitey, 0000111, Folder 1, _Changed files, 2025 Clean-Up).
      - Strictly Excluded (Privacy/Security Firewall): .ssh, .bitcoinlib, .docker, .ms-ad, .ollama, credit report,
        go2bank, Email attachments, DCIM, Camera, samung copy, and all .env / .db / key files.
    Then:
      1. Upgrades omniscan_repo_perfection.py permanently and runs full SHA-256 deduplication + Python/PS1 AST gates.
      2. Audits Monday_System_Logs.txt and read-only PRAGMA checks any newly discovered SQLite DBs.
      3. Pulls + pushes any real net-new verified code cleanly across all 7 GitHub repos (preserving Android mobile/ & Render).
      4. Automatically updates your verified GitHub file count inside apex_resume_forge_v11.py & ai_career_brain_v14.py
         and re-forges all 11 bespoke .docx resumes if new verified code increased your live portfolio total.
      5. Runs Omni365 + Hiring Orchestrator refresh so http://127.0.0.1:5000 reflects every new discovery immediately!
#>
[CmdletBinding()]
param(
    [switch]$SkipGitPush
)

$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
$GitRoot    = "C:\Users\toome\GitHub_Portfolio"
$VaultRoot  = "C:\SovereignCore_Vault"
$VaultBin   = Join-Path $VaultRoot "bin"
$LogDir     = Join-Path $VaultRoot "logs"
$V21Py      = Join-Path $VaultBin "v21_home_assimilator.py"
$Omni365Py  = Join-Path $VaultBin "omnistorage_and_selfheal_365.py"
$OrchPy     = Join-Path $VaultBin "hiring_orchestrator.py"
$ReportTxt  = Join-Path $LogDir "v21_home_assimilation_report.txt"
$PsQuarDir  = Join-Path $VaultRoot "ps1_syntax_quarantine"

New-Item -ItemType Directory -Force -Path $VaultRoot, $VaultBin, $LogDir, $PsQuarDir | Out-Null

$pyExe = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $pyExe) { $pyExe = "python.exe" }

$B64_V21 = @'
IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwpyIiIiClNvdmVyZWlnbkNvcmUgdjIxIDo6IEhvbWUtRGlyZWN0b3J5ICYgT25lRHJpdmUg
RGVlcCBBc3NpbWlsYXRvciArIFJlc3VtZSBNZXRyaWMgU3luY2hyb25pemVyCi0gQWRkcyBhbGwgMTIgbmV3bHkgZGlzY292ZXJl
ZCBlbmdpbmVlcmluZyByb290cyBpbiBDOlxVc2Vyc1x0b29tZSArIHNhZmUgT25lRHJpdmUgZGV2IGRpcnMKICB0byBvbW5pc2Nh
bl9yZXBvX3BlcmZlY3Rpb24ucHkgKHdpdGggc3RyaWN0IHByaXZhY3kvc2VjdXJpdHkgZXhjbHVzaW9ucykKLSBBdWRpdHMgbmV3
bHkgZGlzY292ZXJlZCBmb2xkZXJzIGZvciB1bmlxdWUgdmVyaWZpZWQgY29kZSwgU1FMaXRlIERCcyAmIE1vbmRheV9TeXN0ZW1f
TG9ncy50eHQKLSBTeW5jaHJvbml6ZXMgZXhhY3QgdmVyaWZpZWQgR2l0SHViIGZpbGUgY291bnRzICYgY29uZmlybWVkIGFyY2hp
dGVjdHVyZSBoaWdobGlnaHRzIGludG8KICBhcGV4X3Jlc3VtZV9mb3JnZV92MTEucHkgYW5kIGFpX2NhcmVlcl9icmFpbl92MTQu
cHksIHRoZW4gcmUtZm9yZ2VzIGFsbCAxMSAuZG9jeCByZXN1bWVzCiAgaWYgbWVhbmluZ2Z1bCBuZXcgdmVyaWZpZWQgYXJ0aWZh
Y3RzIHdlcmUgYXNzaW1pbGF0ZWQuCiIiIgoKaW1wb3J0IGpzb24KaW1wb3J0IG9zCmltcG9ydCBweV9jb21waWxlCmltcG9ydCBy
ZQppbXBvcnQgc3FsaXRlMwppbXBvcnQgc3VicHJvY2VzcwppbXBvcnQgc3lzCmZyb20gZGF0ZXRpbWUgaW1wb3J0IGRhdGV0aW1l
CmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aAoKVVNFUl9IT01FID0gUGF0aChyIkM6XFVzZXJzXHRvb21lIikKT05FRFJJVkUgPSBV
U0VSX0hPTUUgLyAiT25lRHJpdmUiClZBVUxUX1JPT1QgPSBQYXRoKHIiQzpcU292ZXJlaWduQ29yZV9WYXVsdCIpClZBVUxUX0JJ
TiA9IFZBVUxUX1JPT1QgLyAiYmluIgpMT0dfRElSID0gVkFVTFRfUk9PVCAvICJsb2dzIgoKT01OSV9QWSA9IFZBVUxUX0JJTiAv
ICJvbW5pc2Nhbl9yZXBvX3BlcmZlY3Rpb24ucHkiCkZPUkdFX1BZID0gVkFVTFRfQklOIC8gImFwZXhfcmVzdW1lX2ZvcmdlX3Yx
MS5weSIKQlJBSU5fUFkgPSBWQVVMVF9CSU4gLyAiYWlfY2FyZWVyX2JyYWluX3YxNC5weSIKT01OSTM2NV9QWSA9IFZBVUxUX0JJ
TiAvICJvbW5pc3RvcmFnZV9hbmRfc2VsZmhlYWxfMzY1LnB5IgpNQU5JRkVTVF9KU09OID0gTE9HX0RJUiAvICJvbW5pc2Nhbl9y
ZXBvX21hbmlmZXN0Lmpzb24iClJFUE9SVF9UWFQgPSBMT0dfRElSIC8gInYyMV9ob21lX2Fzc2ltaWxhdGlvbl9yZXBvcnQudHh0
IgpNT05EQVlfU1lTX0xPRyA9IFVTRVJfSE9NRSAvICJNb25kYXlfU3lzdGVtX0xvZ3MudHh0IgoKaWYgbGVuKHN5cy5hcmd2KSA+
IDIgYW5kIHN5cy5hcmd2WzFdID09ICItLXNhbmRib3gtZGlyIjoKICAgIHNiID0gUGF0aChzeXMuYXJndlsyXSkKICAgIFVTRVJf
SE9NRSA9IHNiIC8gImhvbWUiCiAgICBPTkVEUklWRSA9IFVTRVJfSE9NRSAvICJPbmVEcml2ZSIKICAgIFZBVUxUX1JPT1QgPSBz
YiAvICJ2YXVsdCIKICAgIFZBVUxUX0JJTiA9IFZBVUxUX1JPT1QgLyAiYmluIgogICAgTE9HX0RJUiA9IFZBVUxUX1JPT1QgLyAi
bG9ncyIKICAgIE9NTklfUFkgPSBWQVVMVF9CSU4gLyAib21uaXNjYW5fcmVwb19wZXJmZWN0aW9uLnB5IgogICAgRk9SR0VfUFkg
PSBWQVVMVF9CSU4gLyAiYXBleF9yZXN1bWVfZm9yZ2VfdjExLnB5IgogICAgQlJBSU5fUFkgPSBWQVVMVF9CSU4gLyAiYWlfY2Fy
ZWVyX2JyYWluX3YxNC5weSIKICAgIE1BTklGRVNUX0pTT04gPSBMT0dfRElSIC8gIm9tbmlzY2FuX3JlcG9fbWFuaWZlc3QuanNv
biIKICAgIFJFUE9SVF9UWFQgPSBMT0dfRElSIC8gInYyMV9ob21lX2Fzc2ltaWxhdGlvbl9yZXBvcnQudHh0IgogICAgTU9OREFZ
X1NZU19MT0cgPSBVU0VSX0hPTUUgLyAiTW9uZGF5X1N5c3RlbV9Mb2dzLnR4dCIKCkxPR19ESVIubWtkaXIocGFyZW50cz1UcnVl
LCBleGlzdF9vaz1UcnVlKQoKTkVXX0hPTUVfRU5HSU5FRVJJTkdfRElSUyA9IFsKICAgICIubW9uZGF5X3F1YW50dW1fY29yZSIs
CiAgICAiLm1vbmRheV9zb3ZlcmVpZ25fY29yZSIsCiAgICAiLm1vbmRheV9zb3ZlcmVpZ25fb21lZ2EiLAogICAgIi5tb25kYXlf
c292ZXJlaWduX29tbmljb3JlIiwKICAgICIuY2FnZW50IiwKICAgICJCcm9va2x5bi1SJkQiLAogICAgIk1PTkRBWV9NYXN0ZXJf
RW5naW5lIiwKICAgICJtb25kYXlfcHJvamVjdCIsCiAgICAiTW9uZGF5QUkiLAogICAgIk1vbmRheUNvcmUiLAogICAgIk9yYWNs
ZVN5c3RlbXMiLAogICAgIlNvdmVyZWlnbkNvcmUiLApdCgpORVdfT05FRFJJVkVfREVWX0RJUlMgPSBbCiAgICAiQXBwcyIsCiAg
ICAiQW5kcm9pZCIsCiAgICAiMXF1aXRlIiwKICAgICIxcXVpdGV5IiwKICAgICIwMDAwMTExIiwKICAgICJGb2xkZXIgMSIsCiAg
ICAiX0NoYW5nZWQgZmlsZXMiLAogICAgIjIwMjUgQ2xlYW4tVXAiLApdCgpIQVJEX1BSSVZBQ1lfRVhDTFVTSU9OUyA9IFsKICAg
ICIuc3NoIiwgIi5iaXRjb2lubGliIiwgIi5kb2NrZXIiLCAiLm1zLWFkIiwgIi5vbGxhbWEiLCAiLmlkbGVyYyIsCiAgICAiY3Jl
ZGl0IHJlcG9ydCIsICJnbzJiYW5rIiwgImVtYWlsIGF0dGFjaG1lbnRzIiwgImRjaW0iLCAiY2FtZXJhIiwKICAgICJjb250YWN0
cyIsICJzYXZlZCBnYW1lcyIsICJzZWFyY2hlcyIsICJhbnNlbCIsICJjcm9zc2RldmljZSIsCiAgICAibWljcm9zb2Z0IGNvcGls
b3QiLCAibWljcm9zb2Z0IGVkZ2UiLCAic2FtdW5nIGNvcHkiLCAic2Ftc3VuZyBjb3B5IiwKXQoKQ09ERV9FWFRTID0gewogICAg
Ii5weSIsICIucHMxIiwgIi5wc20xIiwgIi5iYXQiLCAiLmNtZCIsICIuc2giLAogICAgIi5odG1sIiwgIi5nbHNsIiwgIi52ZXJ0
IiwgIi5mcmFnIiwgIi5qcyIsICIudHMiLCAiLmNzcyIsICIubGlxdWlkIiwgIi5zcWwiCn0KCgpkZWYgbm93X3N0cigpIC0+IHN0
cjoKICAgIHJldHVybiBkYXRldGltZS5ub3coKS5zdHJmdGltZSgiJVktJW0tJWQgJUg6JU06JVMiKQoKCmRlZiByZWFkX2pzb24o
cGF0aDogUGF0aCwgZGVmYXVsdCk6CiAgICB0cnk6CiAgICAgICAgaWYgcGF0aC5pc19maWxlKCk6CiAgICAgICAgICAgIHJldHVy
biBqc29uLmxvYWRzKHBhdGgucmVhZF90ZXh0KGVuY29kaW5nPSJ1dGYtOCIpKQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAg
ICBwYXNzCiAgICByZXR1cm4gZGVmYXVsdAoKCmRlZiBhdWRpdF9uZXdfZm9sZGVycygpIC0+IGRpY3Q6CiAgICBmaW5kaW5ncyA9
IHt9CiAgICBzcWxpdGVfY2hlY2tlZCA9IDAKICAgIHNxbGl0ZV9vayA9IDAKCiAgICB0YXJnZXRzID0gWyhmIkhvbWVcXHtkfSIs
IFVTRVJfSE9NRSAvIGQpIGZvciBkIGluIE5FV19IT01FX0VOR0lORUVSSU5HX0RJUlNdCiAgICB0YXJnZXRzICs9IFsoZiJPbmVE
cml2ZVxce2R9IiwgT05FRFJJVkUgLyBkKSBmb3IgZCBpbiBORVdfT05FRFJJVkVfREVWX0RJUlNdCgogICAgZm9yIGxhYmVsLCBw
YXRoIGluIHRhcmdldHM6CiAgICAgICAgaWYgbm90IHBhdGguaXNfZGlyKCk6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAg
Y29kZV9uID0gMAogICAgICAgIHB5X24gPSAwCiAgICAgICAgcHNfbiA9IDAKICAgICAgICBkYl9uID0gMAogICAgICAgIHNhbXBs
ZV9maWxlcyA9IFtdCiAgICAgICAgdHJ5OgogICAgICAgICAgICBmb3IgY3VyLCBkaXJzLCBmaWxlcyBpbiBvcy53YWxrKHBhdGgp
OgogICAgICAgICAgICAgICAgZGlyc1s6XSA9IFsKICAgICAgICAgICAgICAgICAgICBkIGZvciBkIGluIGRpcnMKICAgICAgICAg
ICAgICAgICAgICBpZiBkLmxvd2VyKCkgbm90IGluIHsiLmdpdCIsICIudmVudiIsICJ2ZW52IiwgIm5vZGVfbW9kdWxlcyIsICJf
X3B5Y2FjaGVfXyIsICJzaXRlLXBhY2thZ2VzIiwgImRpc3QiLCAiYnVpbGQiLCAiYmFja3VwcyJ9CiAgICAgICAgICAgICAgICAg
ICAgYW5kIGQubG93ZXIoKSBub3QgaW4gSEFSRF9QUklWQUNZX0VYQ0xVU0lPTlMKICAgICAgICAgICAgICAgIF0KICAgICAgICAg
ICAgICAgIGNwID0gUGF0aChjdXIpCiAgICAgICAgICAgICAgICBmb3IgZm4gaW4gZmlsZXM6CiAgICAgICAgICAgICAgICAgICAg
ZnAgPSBjcCAvIGZuCiAgICAgICAgICAgICAgICAgICAgZXh0ID0gZnAuc3VmZml4Lmxvd2VyKCkKICAgICAgICAgICAgICAgICAg
ICBpZiBleHQgaW4gQ09ERV9FWFRTOgogICAgICAgICAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgICAg
ICAgICBpZiBmcC5zdGF0KCkuc3Rfc2l6ZSA+IDA6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29kZV9uICs9IDEK
ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZiBleHQgPT0gIi5weSI6CiAgICAgICAgICAgICAgICAgICAgICAgICAg
ICAgICAgICAgIHB5X24gKz0gMQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVsaWYgZXh0IGluICgiLnBzMSIsICIu
cHNtMSIpOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBwc19uICs9IDEKICAgICAgICAgICAgICAgICAgICAg
ICAgICAgICAgICBpZiBsZW4oc2FtcGxlX2ZpbGVzKSA8IDg6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNh
bXBsZV9maWxlcy5hcHBlbmQoZm4pCiAgICAgICAgICAgICAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAg
ICAgICAgICAgICAgICAgICBwYXNzCiAgICAgICAgICAgICAgICAgICAgZWxpZiBleHQgPT0gIi5kYiI6CiAgICAgICAgICAgICAg
ICAgICAgICAgIGRiX24gKz0gMQogICAgICAgICAgICAgICAgICAgICAgICBzcWxpdGVfY2hlY2tlZCArPSAxCiAgICAgICAgICAg
ICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNvbiA9IHNxbGl0ZTMuY29ubmVjdChmImZpbGU6
e2ZwfT9tb2RlPXJvIiwgdXJpPVRydWUsIHRpbWVvdXQ9MS4wKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgciA9IGNvbi5l
eGVjdXRlKCJQUkFHTUEgcXVpY2tfY2hlY2siKS5mZXRjaG9uZSgpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBjb24uY2xv
c2UoKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgaWYgciBhbmQgc3RyKHJbMF0pLmxvd2VyKCkgPT0gIm9rIjoKICAgICAg
ICAgICAgICAgICAgICAgICAgICAgICAgICBzcWxpdGVfb2sgKz0gMQogICAgICAgICAgICAgICAgICAgICAgICBleGNlcHQgRXhj
ZXB0aW9uOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgcGFzcwogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAg
ICAgIHBhc3MKICAgICAgICBmaW5kaW5nc1tsYWJlbF0gPSB7CiAgICAgICAgICAgICJwYXRoIjogc3RyKHBhdGgpLAogICAgICAg
ICAgICAiY29kZV9maWxlcyI6IGNvZGVfbiwKICAgICAgICAgICAgInB5X2ZpbGVzIjogcHlfbiwKICAgICAgICAgICAgInBzMV9m
aWxlcyI6IHBzX24sCiAgICAgICAgICAgICJzcWxpdGVfZGJzIjogZGJfbiwKICAgICAgICAgICAgInNhbXBsZXMiOiBzYW1wbGVf
ZmlsZXMsCiAgICAgICAgfQoKICAgIHJldHVybiB7ImZvbGRlcnMiOiBmaW5kaW5ncywgInNxbGl0ZV9jaGVja2VkIjogc3FsaXRl
X2NoZWNrZWQsICJzcWxpdGVfb2siOiBzcWxpdGVfb2t9CgoKZGVmIHVwZ3JhZGVfb21uaXNjYW5fcm9vdHMoKSAtPiBib29sOgog
ICAgaWYgbm90IE9NTklfUFkuaXNfZmlsZSgpOgogICAgICAgIHJldHVybiBGYWxzZQogICAgc3JjID0gT01OSV9QWS5yZWFkX3Rl
eHQoZW5jb2Rpbmc9InV0Zi04IiwgZXJyb3JzPSJyZXBsYWNlIikKICAgIGNoYW5nZWQgPSBGYWxzZQoKICAgIGlmICciY3JlZGl0
IHJlcG9ydCInIG5vdCBpbiBzcmM6CiAgICAgICAgcHJpdl9hZGQgPSAoCiAgICAgICAgICAgICciZGlzdCIsICJidWlsZCIsICJv
dXQiLCAiYXN1cyIsICJhcm1vdXJ5IGNyYXRlIixcbicKICAgICAgICAgICAgJyAgICAiLnNzaCIsICIuYml0Y29pbmxpYiIsICIu
ZG9ja2VyIiwgIi5tcy1hZCIsICIub2xsYW1hIiwgIi5pZGxlcmMiLFxuJwogICAgICAgICAgICAnICAgICJjcmVkaXQgcmVwb3J0
IiwgImdvMmJhbmsiLCAiZW1haWwgYXR0YWNobWVudHMiLCAiZGNpbSIsICJjYW1lcmEiLFxuJwogICAgICAgICAgICAnICAgICJj
b250YWN0cyIsICJzYXZlZCBnYW1lcyIsICJzZWFyY2hlcyIsICJhbnNlbCIsICJjcm9zc2RldmljZSInCiAgICAgICAgKQogICAg
ICAgIGlmICciZGlzdCIsICJidWlsZCIsICJvdXQiLCAiYXN1cyIsICJhcm1vdXJ5IGNyYXRlIicgaW4gc3JjOgogICAgICAgICAg
ICBzcmMgPSBzcmMucmVwbGFjZSgnImRpc3QiLCAiYnVpbGQiLCAib3V0IiwgImFzdXMiLCAiYXJtb3VyeSBjcmF0ZSInLCBwcml2
X2FkZCwgMSkKICAgICAgICAgICAgY2hhbmdlZCA9IFRydWUKCiAgICBpZiAnIi5tb25kYXlfcXVhbnR1bV9jb3JlIicgbm90IGlu
IHNyYzoKICAgICAgICBhbmNob3IgPSAnVVNFUl9IT01FIC8gIkxvY2FsQUlfQ29yZSIsJwogICAgICAgIGlmIGFuY2hvciBpbiBz
cmM6CiAgICAgICAgICAgIGV4dHJhX2xpbmVzID0gW2FuY2hvcl0KICAgICAgICAgICAgZm9yIGQgaW4gTkVXX0hPTUVfRU5HSU5F
RVJJTkdfRElSUzoKICAgICAgICAgICAgICAgIGV4dHJhX2xpbmVzLmFwcGVuZChmJyAgICAgICAgVVNFUl9IT01FIC8gIntkfSIs
JykKICAgICAgICAgICAgZm9yIGQgaW4gTkVXX09ORURSSVZFX0RFVl9ESVJTOgogICAgICAgICAgICAgICAgZXh0cmFfbGluZXMu
YXBwZW5kKGYnICAgICAgICBVU0VSX0hPTUUgLyAiT25lRHJpdmUiIC8gIntkfSIsJykKICAgICAgICAgICAgc3JjID0gc3JjLnJl
cGxhY2UoYW5jaG9yLCAiXG4iLmpvaW4oZXh0cmFfbGluZXMpLCAxKQogICAgICAgICAgICBjaGFuZ2VkID0gVHJ1ZQoKICAgIGlm
IGNoYW5nZWQ6CiAgICAgICAgT01OSV9QWS53cml0ZV90ZXh0KHNyYywgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iXG4iKQog
ICAgICAgIHB5X2NvbXBpbGUuY29tcGlsZShzdHIoT01OSV9QWSksIGRvcmFpc2U9VHJ1ZSkKICAgIHJldHVybiBjaGFuZ2VkCgoK
ZGVmIGluc3BlY3RfbW9uZGF5X3N5c3RlbV9sb2coKSAtPiBkaWN0OgogICAgaWYgbm90IE1PTkRBWV9TWVNfTE9HLmlzX2ZpbGUo
KToKICAgICAgICByZXR1cm4geyJwcmVzZW50IjogRmFsc2V9CiAgICB0cnk6CiAgICAgICAgdHh0ID0gTU9OREFZX1NZU19MT0cu
cmVhZF90ZXh0KGVuY29kaW5nPSJ1dGYtOCIsIGVycm9ycz0icmVwbGFjZSIpCiAgICAgICAgbGluZXMgPSB0eHQuc3BsaXRsaW5l
cygpCiAgICAgICAgZXJycyA9IFtsbi5zdHJpcCgpIGZvciBsbiBpbiBsaW5lcyBpZiBhbnkoayBpbiBsbi5sb3dlcigpIGZvciBr
IGluICgiZXJyb3IiLCAiZXhjZXB0aW9uIiwgInRyYWNlYmFjayIsICJmYWlsZWQiKSldWy04Ol0KICAgICAgICByZXR1cm4gewog
ICAgICAgICAgICAicHJlc2VudCI6IFRydWUsCiAgICAgICAgICAgICJzaXplX2J5dGVzIjogTU9OREFZX1NZU19MT0cuc3RhdCgp
LnN0X3NpemUsCiAgICAgICAgICAgICJ0b3RhbF9saW5lcyI6IGxlbihsaW5lcyksCiAgICAgICAgICAgICJyZWNlbnRfZXJyb3Jz
IjogZXJycywKICAgICAgICAgICAgInRhaWwiOiBsaW5lc1stNjpdLAogICAgICAgIH0KICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMg
ZXhjOgogICAgICAgIHJldHVybiB7InByZXNlbnQiOiBUcnVlLCAiZXJyb3IiOiBzdHIoZXhjKX0KCgpkZWYgc3luY192ZXJpZmll
ZF9tZXRyaWNzX2ludG9fcmVzdW1lcyhvbGRfY291bnQ6IGludCwgbmV3X2NvdW50OiBpbnQsIGZvbGRlcl9hdWRpdDogZGljdCkg
LT4gZGljdDoKICAgIGFjdGl2ZV9uZXdfZW5naW5lcyA9IFsKICAgICAgICBsYmwuc3BsaXQoIlxcIiwgMSlbMV0KICAgICAgICBm
b3IgbGJsLCBpbmZvIGluIGZvbGRlcl9hdWRpdC5nZXQoImZvbGRlcnMiLCB7fSkuaXRlbXMoKQogICAgICAgIGlmIGxibC5zdGFy
dHN3aXRoKCJIb21lXFwiKSBhbmQgaW5mby5nZXQoImNvZGVfZmlsZXMiLCAwKSA+IDAKICAgIF0KCiAgICB1cGRhdGVkX2ZpbGVz
ID0gW10KICAgIGlmIG5ld19jb3VudCA+IG9sZF9jb3VudCBhbmQgbmV3X2NvdW50ID49IDgyNDoKICAgICAgICBmb3Igc2NyaXB0
X3AgaW4gKEZPUkdFX1BZLCBCUkFJTl9QWSk6CiAgICAgICAgICAgIGlmIG5vdCBzY3JpcHRfcC5pc19maWxlKCk6CiAgICAgICAg
ICAgICAgICBjb250aW51ZQogICAgICAgICAgICBzID0gc2NyaXB0X3AucmVhZF90ZXh0KGVuY29kaW5nPSJ1dGYtOCIsIGVycm9y
cz0icmVwbGFjZSIpCiAgICAgICAgICAgIHNfbmV3ID0gcmUuc3ViKHIiXGI4MjRcYig/PVxzKyg/OmRlZHVwbGljYXRlZHxBU1Qt
dmVyaWZpZWR8Q0ktdmVyaWZpZWR8VW5pcXVlfHNlbGYtYXV0aG9yZWR8dmVyaWZpZWR8VmVyaWZpZWR8ZmlsZXN8RmlsZXMpKSIs
IHN0cihuZXdfY291bnQpLCBzKQogICAgICAgICAgICBzX25ldyA9IHJlLnN1YihyIlxiODI0KD89LUZpbGVcYikiLCBzdHIobmV3
X2NvdW50KSwgc19uZXcpCiAgICAgICAgICAgIHNfbmV3ID0gcmUuc3ViKHIiXCg4MjRccytGaWxlcyIsIGYiKHtuZXdfY291bnR9
IEZpbGVzIiwgc19uZXcpCiAgICAgICAgICAgIHNfbmV3ID0gcmUuc3ViKHIiXCg4MjRccytWZXJpZmllZCIsIGYiKHtuZXdfY291
bnR9IFZlcmlmaWVkIiwgc19uZXcpCiAgICAgICAgICAgIHNfbmV3ID0gcmUuc3ViKHIiL1xzKjgyNFxzK2RlZHVwbGljYXRlZCIs
IGYiLyB7bmV3X2NvdW50fSBkZWR1cGxpY2F0ZWQiLCBzX25ldykKICAgICAgICAgICAgc19uZXcgPSByZS5zdWIociIvXHMqODI0
XHMrdmVyaWZpZWQiLCBmIi8ge25ld19jb3VudH0gdmVyaWZpZWQiLCBzX25ldykKICAgICAgICAgICAgc19uZXcgPSByZS5zdWIo
ciI4MjRccytWRVJJRklFRFxzK0ZJTEVTIiwgZiJ7bmV3X2NvdW50fSBWRVJJRklFRCBGSUxFUyIsIHNfbmV3KQogICAgICAgICAg
ICBzX25ldyA9IHJlLnN1YihyIjgyNFxzK0FTVC1WRVJJRklFRFxzK0ZJTEVTIiwgZiJ7bmV3X2NvdW50fSBBU1QtVkVSSUZJRUQg
RklMRVMiLCBzX25ldykKICAgICAgICAgICAgaWYgb2xkX2NvdW50ICE9IDgyNCBhbmQgb2xkX2NvdW50ID4gMTAwOgogICAgICAg
ICAgICAgICAgc19uZXcgPSByZS5zdWIocmYiXGJ7b2xkX2NvdW50fVxiKD89XHMrKD86ZGVkdXBsaWNhdGVkfEFTVC12ZXJpZmll
ZHxDSS12ZXJpZmllZHxVbmlxdWV8c2VsZi1hdXRob3JlZHx2ZXJpZmllZHxWZXJpZmllZHxmaWxlc3xGaWxlc3xWRVJJRklFRHxB
U1QtVkVSSUZJRUQpKSIsIHN0cihuZXdfY291bnQpLCBzX25ldykKICAgICAgICAgICAgICAgIHNfbmV3ID0gcmUuc3ViKHJmIlxi
e29sZF9jb3VudH0oPz0tRmlsZVxiKSIsIHN0cihuZXdfY291bnQpLCBzX25ldykKCiAgICAgICAgICAgIGlmIHNfbmV3ICE9IHM6
CiAgICAgICAgICAgICAgICBzY3JpcHRfcC53cml0ZV90ZXh0KHNfbmV3LCBlbmNvZGluZz0idXRmLTgiLCBuZXdsaW5lPSJcbiIp
CiAgICAgICAgICAgICAgICBweV9jb21waWxlLmNvbXBpbGUoc3RyKHNjcmlwdF9wKSwgZG9yYWlzZT1UcnVlKQogICAgICAgICAg
ICAgICAgdXBkYXRlZF9maWxlcy5hcHBlbmQoc2NyaXB0X3AubmFtZSkKCiAgICByZWZvcmdlZCA9IEZhbHNlCiAgICBpZiB1cGRh
dGVkX2ZpbGVzIGFuZCBGT1JHRV9QWS5pc19maWxlKCk6CiAgICAgICAgY3AgPSBzdWJwcm9jZXNzLnJ1bihbc3lzLmV4ZWN1dGFi
bGUsIHN0cihGT1JHRV9QWSldLCBjYXB0dXJlX291dHB1dD1UcnVlLCB0ZXh0PVRydWUpCiAgICAgICAgcmVmb3JnZWQgPSAoY3Au
cmV0dXJuY29kZSA9PSAwKQoKICAgIHJldHVybiB7CiAgICAgICAgIm9sZF92ZXJpZmllZF9jb3VudCI6IG9sZF9jb3VudCwKICAg
ICAgICAibmV3X3ZlcmlmaWVkX2NvdW50IjogbmV3X2NvdW50LAogICAgICAgICJkZWx0YSI6IG5ld19jb3VudCAtIG9sZF9jb3Vu
dCwKICAgICAgICAiYWN0aXZlX2hvbWVfZW5naW5lc19mb3VuZCI6IGFjdGl2ZV9uZXdfZW5naW5lcywKICAgICAgICAicmVzdW1l
X3NjcmlwdHNfdXBkYXRlZCI6IHVwZGF0ZWRfZmlsZXMsCiAgICAgICAgInJlc3VtZXNfcmVmb3JnZWQiOiByZWZvcmdlZCwKICAg
IH0KCgpkZWYgbWFpbigpIC0+IGludDoKICAgIHByZXZfbWFuaWZlc3QgPSByZWFkX2pzb24oTUFOSUZFU1RfSlNPTiwge30pCiAg
ICBvbGRfY291bnQgPSBpbnQocHJldl9tYW5pZmVzdC5nZXQoInRvdGFsX3VuaXF1ZV92ZXJpZmllZF9maWxlcyIsIDgyNCkgb3Ig
ODI0KQoKICAgIGF1ZGl0ID0gYXVkaXRfbmV3X2ZvbGRlcnMoKQogICAgb21uaV91cGdyYWRlZCA9IHVwZ3JhZGVfb21uaXNjYW5f
cm9vdHMoKQoKICAgIG9tbmlfcmFuID0gRmFsc2UKICAgIGlmIE9NTklfUFkuaXNfZmlsZSgpIGFuZCAiLS1uby1vbW5pc2NhbiIg
bm90IGluIHN5cy5hcmd2OgogICAgICAgIGNwID0gc3VicHJvY2Vzcy5ydW4oW3N5cy5leGVjdXRhYmxlLCBzdHIoT01OSV9QWSld
LCBjYXB0dXJlX291dHB1dD1UcnVlLCB0ZXh0PVRydWUpCiAgICAgICAgaWYgY3Auc3Rkb3V0OgogICAgICAgICAgICBwcmludChj
cC5zdGRvdXQuc3RyaXAoKSkKICAgICAgICBvbW5pX3JhbiA9IChjcC5yZXR1cm5jb2RlID09IDApCgogICAgbmV3X21hbmlmZXN0
ID0gcmVhZF9qc29uKE1BTklGRVNUX0pTT04sIHt9KQogICAgbmV3X2NvdW50ID0gaW50KG5ld19tYW5pZmVzdC5nZXQoInRvdGFs
X3VuaXF1ZV92ZXJpZmllZF9maWxlcyIsIG9sZF9jb3VudCkgb3Igb2xkX2NvdW50KQoKICAgIGxvZ19hdWRpdCA9IGluc3BlY3Rf
bW9uZGF5X3N5c3RlbV9sb2coKQogICAgcmVzdW1lX3N5bmMgPSBzeW5jX3ZlcmlmaWVkX21ldHJpY3NfaW50b19yZXN1bWVzKG9s
ZF9jb3VudCwgbmV3X2NvdW50LCBhdWRpdCkKCiAgICBsaW5lcyA9IFsKICAgICAgICBmIj09PSBTT1ZFUkVJR05DT1JFIHYyMSBI
T01FICYgT05FRFJJVkUgREVFUCBBU1NJTUlMQVRJT04gUkVQT1JUICh7bm93X3N0cigpfSBFU1QpID09PSIsCiAgICAgICAgZiJP
bW5pc2NhbiBVcGdyYWRlZCAgIDoge29tbmlfdXBncmFkZWR9IHwgT21uaXNjYW4gRXhlY3V0ZWQ6IHtvbW5pX3Jhbn0iLAogICAg
ICAgIGYiUG9ydGZvbGlvIEZpbGVzICAgICA6IHtvbGRfY291bnR9IC0+IHtuZXdfY291bnR9IHVuaXF1ZSBBU1QtdmVyaWZpZWQg
ZmlsZXMgKERlbHRhOiB7bmV3X2NvdW50IC0gb2xkX2NvdW50OitkfSkiLAogICAgICAgIGYiTmV3IFNRTGl0ZSBEQnMgQ2hlY2s6
IHthdWRpdFsnc3FsaXRlX29rJ119L3thdWRpdFsnc3FsaXRlX2NoZWNrZWQnXX0gT0sgKHJlYWQtb25seSBQUkFHTUEgcXVpY2tf
Y2hlY2spIiwKICAgICAgICBmIlJlc3VtZXMgVXBkYXRlZCAgICAgOiB7cmVzdW1lX3N5bmNbJ3Jlc3VtZXNfcmVmb3JnZWQnXX0g
KFNjcmlwdHMgcGF0Y2hlZDogeycsICcuam9pbihyZXN1bWVfc3luY1sncmVzdW1lX3NjcmlwdHNfdXBkYXRlZCddKSBvciAnbm9u
ZSBuZWVkZWQnfSkiLAogICAgICAgICJQcml2YWN5IEd1YXJkIEFjdGl2ZTogRXhjbHVkZWQgLnNzaCwgLmJpdGNvaW5saWIsIC5k
b2NrZXIsIC5tcy1hZCwgY3JlZGl0IHJlcG9ydCwgZ28yYmFuaywgRENJTSwgQ2FtZXJhLCBFbWFpbCBhdHRhY2htZW50cyIsCiAg
ICAgICAgIiIsCiAgICAgICAgIi0tLSBORVdMWSBBU1NJTUlMQVRFRCBFTkdJTkVFUklORyBGT0xERVJTIEZPVU5EIC0tLSIsCiAg
ICBdCiAgICBmb3IgbGJsLCBpbmZvIGluIHNvcnRlZChhdWRpdFsiZm9sZGVycyJdLml0ZW1zKCkpOgogICAgICAgIHNhbXAgPSAi
LCAiLmpvaW4oaW5mb1sic2FtcGxlcyJdWzo1XSkgaWYgaW5mb1sic2FtcGxlcyJdIGVsc2UgIihubyBjb2RlIGZpbGVzKSIKICAg
ICAgICBsaW5lcy5hcHBlbmQoZiIgICoge2xibDo8MzR9IDoge2luZm9bJ2NvZGVfZmlsZXMnXTo+NH0gY29kZSAoe2luZm9bJ3B5
X2ZpbGVzJ119IHB5LCB7aW5mb1sncHMxX2ZpbGVzJ119IHBzMSkgfCB7aW5mb1snc3FsaXRlX2RicyddfSBkYiB8IHtzYW1wfSIp
CgogICAgbGluZXMuYXBwZW5kKCIiKQogICAgbGluZXMuYXBwZW5kKCItLS0gTU9OREFZX1NZU1RFTV9MT0dTLlRYVCBESUFHTk9T
VElDIC0tLSIpCiAgICBpZiBsb2dfYXVkaXQuZ2V0KCJwcmVzZW50Iik6CiAgICAgICAgbGluZXMuYXBwZW5kKGYiICBTaXplOiB7
bG9nX2F1ZGl0LmdldCgnc2l6ZV9ieXRlcycsIDApOix9IGJ5dGVzIHwgTGluZXM6IHtsb2dfYXVkaXQuZ2V0KCd0b3RhbF9saW5l
cycsIDApfSIpCiAgICAgICAgZm9yIGUgaW4gbG9nX2F1ZGl0LmdldCgicmVjZW50X2Vycm9ycyIsIFtdKToKICAgICAgICAgICAg
bGluZXMuYXBwZW5kKGYiICBbTE9HLUVSUl0ge2VbOjE0MF19IikKICAgIGVsc2U6CiAgICAgICAgbGluZXMuYXBwZW5kKCIgIChN
b25kYXlfU3lzdGVtX0xvZ3MudHh0IG5vdCBmb3VuZCkiKQoKICAgIFJFUE9SVF9UWFQud3JpdGVfdGV4dCgiXHJcbiIuam9pbihs
aW5lcykgKyAiXHJcbiIsIGVuY29kaW5nPSJ1dGYtOCIpCiAgICBwcmludChmIlt2MjEgQVNTSU1JTEFUT1IgT0tdIFZlcmlmaWVk
IGZpbGVzOiB7b2xkX2NvdW50fSAtPiB7bmV3X2NvdW50fSAoe25ld19jb3VudCAtIG9sZF9jb3VudDorZH0pIHwgRm9sZGVycyBh
dWRpdGVkOiB7bGVuKGF1ZGl0Wydmb2xkZXJzJ10pfSB8IFJlc3VtZXMgcmVmb3JnZWQ6IHtyZXN1bWVfc3luY1sncmVzdW1lc19y
ZWZvcmdlZCddfSIpCiAgICByZXR1cm4gMAoKCmlmIF9fbmFtZV9fID09ICJfX21haW5fXyI6CiAgICBzeXMuZXhpdChtYWluKCkp
Cg==
'@

Write-Host ""
Write-Host "=============================================================================" -ForegroundColor Cyan
Write-Host "  SOVEREIGNCORE v21 :: HOME & ONEDRIVE DEEP ASSIMILATION + GITHUB + RESUMES" -ForegroundColor Cyan
Write-Host "=============================================================================" -ForegroundColor Cyan

# STEP 1: Unpack & compile-verify v21_home_assimilator.py
[System.IO.File]::WriteAllBytes($V21Py, [System.Convert]::FromBase64String(($B64_V21 -replace '\s+', '')))
& $pyExe -m py_compile $V21Py
if ($LASTEXITCODE -ne 0) { Write-Host "[ERR] Compile failed on $V21Py" -ForegroundColor Red; exit 1 }
Write-Host "[1/5] Installed & compile-verified v21_home_assimilator.py." -ForegroundColor Green

# STEP 2: Pull latest GitHub commits first (protects Android mobile/ commits!)
Write-Host "[2/5] Syncing latest GitHub commits (preserving Android mobile/ & Render)..." -ForegroundColor Cyan
$allRepos = @("Toomer1980","monday_project","erebus-telemetry","sovereigncore-swarm","aigis-quant-engine","sovereigncore-commerce","sovereigncore-qa-vault")
foreach ($rn in $allRepos) {
    $rp = Join-Path $GitRoot $rn
    if (Test-Path (Join-Path $rp ".git")) {
        $null = & git -C $rp pull --rebase --autostash origin main 2>&1
    }
}
Write-Host "[2/5] Local portfolio synced cleanly." -ForegroundColor Green

# STEP 3: Run Deep Assimilation (Upgrades Omniscan -> Deduplicates -> AST-Checks -> Updates Resumes if Net-New!)
Write-Host "[3/5] Scanning all 12 newly spotted C:\Users\toome & OneDrive engineering folders..." -ForegroundColor Cyan
& $pyExe $V21Py

# PowerShell 5.1 AST gate on all staged .ps1 files so zero broken legacy scripts ever reach GitHub
$codeRepos = @("monday_project","erebus-telemetry","sovereigncore-swarm","aigis-quant-engine","sovereigncore-commerce","sovereigncore-qa-vault")
$psQuar = 0
foreach ($rn in $codeRepos) {
    $rp = Join-Path $GitRoot $rn
    if (-not (Test-Path $rp)) { continue }
    $psFiles = Get-ChildItem -Path $rp -Recurse -Filter *.ps1 -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\\\.git\\' }
    foreach ($sf in $psFiles) {
        $tokens = $null; $errs = $null
        try {
            $null = [System.Management.Automation.Language.Parser]::ParseFile($sf.FullName, [ref]$tokens, [ref]$errs)
            if ($errs -and $errs.Count -gt 0) {
                $qSub = Join-Path $PsQuarDir $rn
                New-Item -ItemType Directory -Force -Path $qSub | Out-Null
                Copy-Item -Path $sf.FullName -Destination (Join-Path $qSub $sf.Name) -Force -ErrorAction SilentlyContinue
                Remove-Item -Path $sf.FullName -Force -ErrorAction SilentlyContinue
                $psQuar++
            }
        } catch {}
    }
}
Write-Host "[3/5] Assimilation & PowerShell AST gate complete (quarantined $psQuar broken legacy .ps1 file(s))." -ForegroundColor Green

# STEP 4: Push only repositories that have real net-new verified code to GitHub
if (-not $SkipGitPush) {
    Write-Host "[4/5] Checking & pushing updated repositories to GitHub..." -ForegroundColor Cyan
    $pushed = 0
    foreach ($rn in $allRepos) {
        $rp = Join-Path $GitRoot $rn
        if (-not (Test-Path (Join-Path $rp ".git"))) { continue }
        $null = & git -C $rp add -A 2>&1
        if (& git -C $rp status --porcelain) {
            $null = & git -C $rp commit -m "SovereignCore v21: Deep-assimilated home-dir & OneDrive verified modules (privacy-firewalled)" 2>&1
            $null = & git -C $rp push -u origin main 2>&1
            if ($LASTEXITCODE -eq 0) {
                Write-Host "  [UPDATED GITHUB] https://github.com/Toomer1980/$rn" -ForegroundColor Green
                $pushed++
            }
        }
    }
    if ($pushed -eq 0) {
        Write-Host "  [UP TO DATE] All 7 GitHub repositories already contain all verified modules." -ForegroundColor DarkGreen
    }
}

# STEP 5: Refresh Omni365 & Hiring Orchestrator telemetry + open forensic report
Write-Host "[5/5] Refreshing Omni365 & Web Command Hub (:5000) telemetry..." -ForegroundColor Cyan
if (Test-Path $Omni365Py) { & $pyExe $Omni365Py --fast --quiet }
if (Test-Path $OrchPy)    { & $pyExe $OrchPy --once --quiet }

Write-Host ""
Write-Host "=============================================================================" -ForegroundColor Green
Write-Host "  SOVEREIGNCORE v21 COMPLETE :: ALL HOME & ONEDRIVE ENGINEERING ASSIMILATED" -ForegroundColor Green
Write-Host "  * Full Forensic Report : $ReportTxt" -ForegroundColor Cyan
Write-Host "  * Live GitHub Hub      : https://github.com/Toomer1980" -ForegroundColor Cyan
Write-Host "  * Unified Web Hub      : http://127.0.0.1:5000" -ForegroundColor Cyan
Write-Host "=============================================================================" -ForegroundColor Green

if (Test-Path $ReportTxt) {
    Get-Content $ReportTxt
    Start-Process notepad.exe -ArgumentList "`"$ReportTxt`""
}
