[CmdletBinding()]
param(
    [string]$RepoPath = "C:\Users\toome\monday_project",
    [string]$GatewayUrl = "https://sovereigncore-gateway.onrender.com/health",
    [switch]$CleanOrphanPush,
    [switch]$Push
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path (Join-Path $RepoPath ".git"))) {
    throw "No .git repository found at $RepoPath"
}

Set-Location $RepoPath
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$skipDirs = @(".venv", "venv", "__pycache__", ".git", "_ops_logs")

Write-Host "=== SovereignCore Repair & Gate (PS 5.1) ===" -ForegroundColor Cyan

# 1. Keep _ops_logs/ ignored and out of Git index
$gitignore = Join-Path $RepoPath ".gitignore"
if (-not (Test-Path $gitignore)) {
    [System.IO.File]::WriteAllText($gitignore, "_ops_logs/`n", $utf8NoBom)
    Write-Host "[FIX] Created .gitignore with _ops_logs/" -ForegroundColor Green
} else {
    $giText = [System.IO.File]::ReadAllText($gitignore)
    if ($giText -notmatch "(?m)^_ops_logs/?\r?$") {
        $sep = if ($giText.EndsWith("`n")) { "" } else { "`r`n" }
        [System.IO.File]::WriteAllText($gitignore, ($giText + $sep + "_ops_logs/`n"), $utf8NoBom)
        Write-Host "[FIX] Added _ops_logs/ to .gitignore" -ForegroundColor Green
    }
}
git rm -r --cached --ignore-unmatch _ops_logs 2>$null | Out-Null

# 2. Scrub literal Stripe test/live/restricted keys in master_catchup.py
$catchup = Join-Path $RepoPath "master_catchup.py"
if (Test-Path $catchup) {
    $raw = [System.IO.File]::ReadAllText($catchup)
    $scrubbed = [regex]::Replace($raw, '(sk|rk)_(test|live)_[A-Za-z0-9]{10,}', 'os.environ.get("STRIPE_SECRET_KEY", "")')
    if ($scrubbed -ne $raw) {
        [System.IO.File]::WriteAllText($catchup, $scrubbed, $utf8NoBom)
        Write-Host "[FIX] Scrubbed hardcoded Stripe key(s) in master_catchup.py" -ForegroundColor Green
    } else {
        Write-Host "[OK] No literal Stripe keys in master_catchup.py" -ForegroundColor DarkGray
    }
}

# 3. Strip UTF-8 BOM from .py files and escape lone \U in step1_backend.py
$pyFiles = Get-ChildItem -Path $RepoPath -Recurse -Filter "*.py" | Where-Object {
    $p = $_.FullName
    -not ($skipDirs | Where-Object { $p -match ("\\" + [regex]::Escape($_) + "\\") })
}

$bomCount = 0
foreach ($f in $pyFiles) {
    $bytes = [System.IO.File]::ReadAllBytes($f.FullName)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        $trimmed = New-Object byte[] ($bytes.Length - 3)
        [Array]::Copy($bytes, 3, $trimmed, 0, $trimmed.Length)
        [System.IO.File]::WriteAllBytes($f.FullName, $trimmed)
        $bomCount++
    }
}
Write-Host "[BOM] Stripped UTF-8 BOM from $bomCount Python file(s)." -ForegroundColor Cyan

foreach ($stepName in @("step1_backend.py", "src\python\step1_backend.py")) {
    $stepPath = Join-Path $RepoPath $stepName
    if (Test-Path $stepPath) {
        $sText = [System.IO.File]::ReadAllText($stepPath)
        $sFixed = [regex]::Replace($sText, '(?<!\\)\\U([0-9A-Fa-f]{0,7})', '\\U$1')
        if ($sFixed -ne $sText) {
            [System.IO.File]::WriteAllText($stepPath, $sFixed, $utf8NoBom)
            Write-Host "[FIX] Escaped lone \U in $stepName" -ForegroundColor Green
        }
    }
}

# 4. Run Python AST syntax gate across all non-excluded .py files
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) { throw "python not found in PATH." }

$astErrors = New-Object System.Collections.Generic.List[string]
foreach ($f in $pyFiles) {
    $escaped = $f.FullName.Replace("\", "\\").Replace("'", "\'")
    $out = & python -c "import ast; ast.parse(open(r'$f.FullName', encoding='utf-8').read(), filename=r'$f.FullName')" 2>&1
    if ($LASTEXITCODE -ne 0) {
        $astErrors.Add("$($f.FullName): $($out -join ' ')")
    }
}
if ($astErrors.Count -gt 0) {
    Write-Host "[FAIL] AST syntax gate errors:" -ForegroundColor Red
    $astErrors | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    throw "Fix AST syntax errors before committing/pushing."
}
Write-Host "[PASS] AST syntax gate clean across $($pyFiles.Count) Python file(s)." -ForegroundColor Green

# 5. Scan working tree for hardcoded Stripe secrets
$scanTargets = Get-ChildItem -Path $RepoPath -Recurse -Include "*.py","*.env","*.ps1","*.yml","*.yaml","*.json","*.ts","*.js" | Where-Object {
    $p = $_.FullName
    -not ($skipDirs | Where-Object { $p -match ("\\" + [regex]::Escape($_) + "\\") })
}
$secretHits = $scanTargets | Select-String -Pattern '(sk|rk)_(test|live)_[A-Za-z0-9]{10,}' -ErrorAction SilentlyContinue
if ($secretHits) {
    Write-Host "[FAIL] Potential hardcoded secret(s) found:" -ForegroundColor Red
    $secretHits | ForEach-Object { Write-Host "  $($_.Path):$($_.LineNumber)" -ForegroundColor Red }
    throw "Remove hardcoded secrets before pushing."
}
Write-Host "[PASS] Secret scan clean." -ForegroundColor Green

# 6. Check Render gateway health
try {
    $resp = Invoke-WebRequest -Uri $GatewayUrl -Method Get -TimeoutSec 20 -UseBasicParsing
    Write-Host "[PASS] Gateway HTTP $($resp.StatusCode) at $GatewayUrl" -ForegroundColor Green
} catch {
    Write-Host "[WARN] Gateway check failed: $($_.Exception.Message)" -ForegroundColor Yellow
}

# 7. Commit & push
if ($CleanOrphanPush) {
    Write-Host "[GIT] Rebuilding single-commit orphan main to drop old GH013 history..." -ForegroundColor Yellow
    git checkout --orphan clean_main
    git add -A
    git commit -m "chore: clean baseline (BOM stripped, AST pass, secrets scrubbed)"
    git branch -D main
    git branch -m main
    git push --force origin main
} elseif ($Push) {
    if (git status --porcelain) {
        git add -A
        git commit -m "fix(ci): strip BOMs, scrub secrets, pass AST syntax gate"
    }
    git push origin main
} else {
    Write-Host "[DONE] Dry run complete. Pass -CleanOrphanPush (for GH013) or -Push." -ForegroundColor Cyan
}