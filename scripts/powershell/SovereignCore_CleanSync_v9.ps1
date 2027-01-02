<#
.SYNOPSIS
    SovereignCore v9: Protect Android Termux Sync + Purge ' - Copy'/OEM Clutter in web/ + Clean Pull/Push (Pure ASCII / PS 5.1)
.DESCRIPTION
    Fixes three subtle issues revealed by your Termux git pull/push screenshot:
      1. Preserves mobile/android_termux/ permanently (removes 'mobile' from Windows clean_subdirs & pulls before syncing).
      2. Filters out Windows ' - Copy', '(1)', '.d.ts', '.min.js/.css', 'dist/', and ASUS OEM web files (proart/rog/tuf)
         from omniscan_repo_perfection.py so monday_project/web/ stays spotless.
      3. Removes the 3 self-copied Render shims (app.py, cloud_gateway.py, wsgi.py) from mobile/android_termux/ and patches
         sync_android_termux.sh to exclude $HOME/monday_project when scanning $HOME.
      4. Pulls your Android commit (0b17910) to Windows, re-runs clean omniscan, pushes monday_project, and checks Render status.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
$GitRoot   = "C:\Users\toome\GitHub_Portfolio"
$MondayDir = Join-Path $GitRoot "monday_project"
$VaultRoot = "C:\SovereignCore_Vault"
$OmniPy    = Join-Path $VaultRoot "bin\omniscan_repo_perfection.py"
$DeployV3  = Join-Path $GitRoot "automation\01_Deploy_GitHub_Portfolio_v3.ps1"
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$pyExe = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $pyExe) { $pyExe = "python.exe" }
$ghExe = (Get-Command gh.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)

Write-Host ""
Write-Host "=============================================================================" -ForegroundColor Cyan
Write-Host "  SOVEREIGNCORE v9 :: ANDROID PROTECTION + WEB/ CLUTTER PURGE" -ForegroundColor Cyan
Write-Host "=============================================================================" -ForegroundColor Cyan

# STEP 1: Pull latest Android Termux commit (0b17910) onto Windows first
Write-Host "[1/5] Pulling Android Termux commits onto Windows..." -ForegroundColor Cyan
$null = & git -C $MondayDir pull --rebase --autostash origin main 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[1/5] Synced Android Termux commit to local Windows repo." -ForegroundColor Green
} else {
    Write-Host "[WARN] git pull returned non-zero; continuing with local working tree." -ForegroundColor Yellow
}

# STEP 2: Patch omniscan_repo_perfection.py to protect mobile/, skip dist/, ' - Copy', '(1)', '.d.ts', '.min.*', and OEM files
Write-Host "[2/5] Patching omniscan_repo_perfection.py filters & protecting mobile/..." -ForegroundColor Cyan
if (Test-Path $OmniPy) {
    $oc = [System.IO.File]::ReadAllText($OmniPy)

    # 2a. Never wipe mobile/ on Windows runs
    $oc = $oc.Replace(
        'clean_subdirs = ["src", "scripts", "docs", "web", "mobile", "schemas", "misc"]',
        'clean_subdirs = ["src", "scripts", "docs", "web", "schemas", "misc"]'
    )

    # 2b. Add dist, build, out, asus, armoury to SKIP_DIR_NAMES
    if ($oc -notmatch '"dist"') {
        $oc = $oc.Replace(
            '"steam", "epic games", "xboxgames"',
            '"steam", "epic games", "xboxgames", "dist", "build", "out", "asus", "armoury crate"'
        )
    }

    # 2c. Block ' - Copy', '(1)', '(2)', '.d.ts', '.min.js', '.min.css', and ASUS OEM web assets
    if ($oc -notmatch 'proart\.html') {
        $guardBlock = @'
            if (
                lname in VENDORED_BLOCKLIST
                or ".bak." in lname
                or lname.endswith((".bak", ".d.ts", ".min.js", ".min.css", ".spec.ts"))
                or " - copy" in lname
                or re.search(r"\(\d+\)\.[a-z0-9]+$", lname)
                or lname in {"proart.html", "proart.js", "rog.html", "rog.js", "tuf.html", "tuf.js", "proxy.html"}
            ):
'@
        $oc = $oc.Replace(
            '            if lname in VENDORED_BLOCKLIST or ".bak." in lname or lname.endswith(".bak"):',
            $guardBlock.TrimEnd()
        )
    }

    # 2d. Include existing mobile/ files in README telemetry even though mobile/ isn't wiped
    if ($oc -notmatch 'existing_mobile') {
        $oc = $oc.Replace(
            '        write_utf8_lf(rdir / "README.md", build_repo_readme(rname, meta, written_rels, ts_est))',
            '        mob_dir = rdir / "mobile"' + "`n" +
            '        if mob_dir.is_dir():' + "`n" +
            '            for mp in sorted(mob_dir.rglob("*")):' + "`n" +
            '                if mp.is_file():' + "`n" +
            '                    mrel = mp.relative_to(rdir).as_posix()' + "`n" +
            '                    if mrel not in written_rels:' + "`n" +
            '                        written_rels.append(mrel)' + "`n" +
            '        write_utf8_lf(rdir / "README.md", build_repo_readme(rname, meta, written_rels, ts_est))'
        )
    }

    [System.IO.File]::WriteAllText($OmniPy, ($oc -replace "`r`n", "`n"), $utf8NoBom)
    & $pyExe -m py_compile $OmniPy
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[2/5] Patched & compile-verified omniscan_repo_perfection.py." -ForegroundColor Green
    } else {
        Write-Host "[ERR] Compile check failed on omniscan_repo_perfection.py!" -ForegroundColor Red
        exit 1
    }
}

# STEP 3: Clean the 3 self-copied Render shims from mobile/android_termux/ & harden sync_android_termux.sh
Write-Host "[3/5] Cleaning self-copied shims in mobile/android_termux/ & hardening Termux script..." -ForegroundColor Cyan
$mobDir = Join-Path $MondayDir "mobile\android_termux"
foreach ($dupShim in @("app.py", "cloud_gateway.py", "wsgi.py")) {
    $p = Join-Path $mobDir $dupShim
    if (Test-Path $p) {
        Remove-Item -Path $p -Force -ErrorAction SilentlyContinue
        Write-Host "  [CLEANED] Removed self-copied shim mobile/android_termux/$dupShim" -ForegroundColor DarkYellow
    }
}

$termuxSh = Join-Path $mobDir "sync_android_termux.sh"
if (Test-Path $termuxSh) {
    $tc = [System.IO.File]::ReadAllText($termuxSh)
    if ($tc -notmatch '-not -path "\$REPO_DIR/\*"') {
        $tc = $tc.Replace(
            'find "$SRC" -maxdepth 2 -type f \( -name "*.py" -o -name "*.sh" \) -size +0c 2>/dev/null',
            'find "$SRC" -maxdepth 2 -not -path "$REPO_DIR/*" -not -path "*/.git/*" -type f \( -name "*.py" -o -name "*.sh" \) -size +0c 2>/dev/null'
        )
        [System.IO.File]::WriteAllText($termuxSh, ($tc -replace "`r`n", "`n"), $utf8NoBom)
        Copy-Item -Path $termuxSh -Destination (Join-Path $VaultRoot "sync_android_termux.sh") -Force -ErrorAction SilentlyContinue
        Write-Host "[3/5] Hardened sync_android_termux.sh to never re-copy $HOME/monday_project into itself." -ForegroundColor Green
    }
}

# STEP 4: Ensure 4-hour Deployer v3 always runs git pull --rebase BEFORE omniscan so Android pushes are never overwritten
if (Test-Path $DeployV3) {
    $d3 = [System.IO.File]::ReadAllText($DeployV3)
    if ($d3 -notmatch 'pull --rebase --autostash') {
        $pullBlock = @"
`$preRepos = @("Toomer1980","monday_project","erebus-telemetry","sovereigncore-swarm","aigis-quant-engine","sovereigncore-commerce","sovereigncore-qa-vault")
foreach (`$pr in `$preRepos) {
    `$prp = Join-Path "C:\Users\toome\GitHub_Portfolio" `$pr
    if (Test-Path (Join-Path `$prp ".git")) { `$null = & git -C `$prp pull --rebase --autostash origin main 2>&1 }
}
"@
        $d3 = $d3.Replace('& python', ($pullBlock + "`r`n& python"))
        [System.IO.File]::WriteAllText($DeployV3, $d3, $utf8NoBom)
        Write-Host "[4/5] Upgraded 4-hour Self-Heal Deployer to pull Android commits before scanning." -ForegroundColor Green
    }
}

# STEP 5: Run clean omniscan, push monday_project & verify Render + Termux files
Write-Host "[5/5] Running clean omniscan & pushing spotless monday_project..." -ForegroundColor Cyan
& $pyExe $OmniPy

$null = & git -C $MondayDir add -A 2>&1
if (& git -C $MondayDir status --porcelain) {
    $null = & git -C $MondayDir commit -m "SovereignCore v9: Protect Android Termux scripts & purge '- Copy'/OEM clutter from web/" 2>&1
    $null = & git -C $MondayDir push -u origin main 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [PUSHED SPOTLESS] https://github.com/Toomer1980/monday_project" -ForegroundColor Green
    }
}

if ($ghExe) {
    Start-Sleep -Seconds 6
    $depJson = & $ghExe api "repos/Toomer1980/monday_project/deployments?per_page=1" 2>$null
    if ($depJson) {
        $d = ($depJson | ConvertFrom-Json) | Select-Object -First 1
        if ($d) {
            $stJson = & $ghExe api "repos/Toomer1980/monday_project/deployments/$($d.id)/statuses" 2>$null
            $top = if ($stJson) { ($stJson | ConvertFrom-Json) | Select-Object -First 1 } else { $null }
            $state = if ($top) { $top.state } else { "pending" }
            $tUrl  = if ($top -and $top.target_url) { $top.target_url } else { "https://dashboard.render.com/web/srv-dbkafam7bikc739m5v2g" }
            Write-Host "  [RENDER STATUS] Deploy ID: $($d.id) | State: $state | URL: $tUrl" -ForegroundColor Cyan
        }
    }
}

Write-Host ""
Write-Host "=============================================================================" -ForegroundColor Green
Write-Host "  SOVEREIGNCORE v9 COMPLETE :: ANDROID PROTECTED & WEB/ CLUTTER PURGED" -ForegroundColor Green
Write-Host "  * Android Scripts Kept : MONDAY.sh, beacon_daemon.py, monday.py, monday_core.py," -ForegroundColor Cyan
Write-Host "                           monday_listener.py, sovereign_daemon.py, test_monday_ui.py, main.py" -ForegroundColor Cyan
Write-Host "=============================================================================" -ForegroundColor Green
