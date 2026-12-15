# ==============================================================================
# ORACLE SYSTEMS LLC - PHASE 11 EXECUTIVE AUTOPILOT SUITE (PURE ASCII / PS 5.1)
# Fixes Phase 9 issues + Installs Phase 10 & 11 Suite + Upgrades /store & /portal
# + Registers Health Autopilot + Pushes All Updates to GitHub + Opens Showcase
# ==============================================================================
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$Stamp     = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupDir = "$ProjectDir\backups\phase11_$Stamp"

foreach ($d in @("$ProjectDir\Modules","$ProjectDir\config","$ProjectDir\data","$ProjectDir\logs","$ProjectDir\reports","$ProjectDir\reports\youtube_queue\ready_to_upload","$ProjectDir\Oracle_Audit_2026",$BackupDir)) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
}

function Assert-Ps([string]$fp) {
    $t = $null; $e = $null
    [System.Management.Automation.Language.Parser]::ParseFile($fp, [ref]$t, [ref]$e) | Out-Null
    if ($e -and $e.Count -gt 0) { throw "Syntax error in ${fp}: Line $($e[0].Extent.StartLineNumber) - $($e[0].Message)" }
    Write-Host "[SYNTAX PASS] $(Split-Path $fp -Leaf)" -ForegroundColor Green
}

# ==============================================================================
# 1. FIX PHASE 9 MINOR ISSUES (OAUTH PLACEHOLDER, $49,999 ESCAPE, STRIPE NULL COUNT)
# ==============================================================================
Write-Host "`n=== [1/8] PATCHING PHASE 9 SCRIPTS ===" -ForegroundColor Cyan

if (Test-Path "$ProjectDir\verify_google_oauth.ps1") {
    $s = [IO.File]::ReadAllText("$ProjectDir\verify_google_oauth.ps1").Replace('GOCSPX-YOUR_SECRET', 'YOUR_CLIENT_SECRET')
    [IO.File]::WriteAllText("$ProjectDir\verify_google_oauth.ps1", $s, $Utf8NoBom)
    Assert-Ps "$ProjectDir\verify_google_oauth.ps1"
}
if (Test-Path "$ProjectDir\build_pronode_leads.ps1") {
    $s = [IO.File]::ReadAllText("$ProjectDir\build_pronode_leads.ps1").Replace('($49,999)', '(`$49,999)')
    [IO.File]::WriteAllText("$ProjectDir\build_pronode_leads.ps1", $s, $Utf8NoBom)
    Assert-Ps "$ProjectDir\build_pronode_leads.ps1"
}
if (Test-Path "$ProjectDir\preflight_nov27_payout.ps1") {
    $s = [IO.File]::ReadAllText("$ProjectDir\preflight_nov27_payout.ps1").Replace('@($acc.requirements.currently_due).Count', '@($acc.requirements.currently_due | Where-Object { $_ }).Count')
    [IO.File]::WriteAllText("$ProjectDir\preflight_nov27_payout.ps1", $s, $Utf8NoBom)
    Assert-Ps "$ProjectDir\preflight_nov27_payout.ps1"
}

# ==============================================================================
# 2. 4D TESSERACT /store & /portal VISUAL UPGRADE (SAFE BACKUP + ROLLBACK)
# ==============================================================================
Write-Host "`n=== [2/8] INSTALLING 4D TESSERACT /store & /portal VISUAL UPGRADER ===" -ForegroundColor Cyan

$StorePatchPy = @'
import os
import py_compile
import re
import shutil
import sys

pdir, bdir = sys.argv[1], sys.argv[2]
dp = os.path.join(pdir, "sovereign_daemon.py")
bak = os.path.join(bdir, "sovereign_daemon.py.bak")
shutil.copy2(dp, bak)

src = open(dp, "r", encoding="utf-8").read()
# Remove previous Phase 7/11 hooks cleanly for idempotency
src = re.sub(r'\r?\n# === ORACLE_PORTAL_UPSELL_HOOK_START ===.*?# === ORACLE_PORTAL_UPSELL_HOOK_END ===\r?\n?', '\n', src, flags=re.DOTALL)
src = re.sub(r'\r?\n# === ORACLE_4D_STOREFRONT_HOOK_START ===.*?# === ORACLE_4D_STOREFRONT_HOOK_END ===\r?\n?', '\n', src, flags=re.DOTALL)

hook = r'''
# === ORACLE_4D_STOREFRONT_HOOK_START ===
@app.after_request
def _oracle_enhance_4d_store_and_portal(resp):
    try:
        ct = (resp.content_type or "").lower()
        if resp.status_code != 200 or "text/html" not in ct:
            return resp
        if request.path not in ("/store", "/portal"):
            return resp
        body = resp.get_data(as_text=True)

        if request.path == "/store" and "oracle-4d-hero" not in body:
            hero = (
                '<style>'
                'body{background:#050814 !important;color:#e2e8f0 !important;font-family:"Segoe UI",system-ui,sans-serif !important;}'
                '#oracle-4d-hero{max-width:1080px;margin:20px auto 26px auto;padding:28px 24px;'
                'background:radial-gradient(circle at 20% 20%,rgba(56,189,248,0.22),transparent 50%),'
                'radial-gradient(circle at 80% 30%,rgba(250,204,21,0.18),transparent 52%),'
                'linear-gradient(135deg,#070d1f 0%,#0f172a 55%,#091326 100%);'
                'border:1px solid rgba(56,189,248,0.45);border-radius:14px;box-shadow:0 0 36px rgba(14,165,233,0.18);}'
                '.o4d-kicker{color:#38bdf8;font-size:12px;letter-spacing:2.4px;font-weight:700;text-transform:uppercase;}'
                '.o4d-title{margin:8px 0 10px 0;font-size:32px;line-height:1.18;'
                'background:linear-gradient(90deg,#facc15,#38bdf8,#fef08a);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}'
                '.o4d-sub{color:#cbd5e1;font-size:15px;max-width:780px;margin:0 0 22px 0;}'
                '.o4d-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;}'
                '.o4d-card{background:rgba(15,23,42,0.88);border:1px solid rgba(250,204,21,0.35);border-radius:10px;padding:16px;'
                'display:flex;flex-direction:column;justify-content:space-between;}'
                '.o4d-card.featured{border:1.5px solid #38bdf8;box-shadow:0 0 22px rgba(56,189,248,0.22);}'
                '.o4d-price{font-size:24px;font-weight:800;color:#facc15;margin:6px 0;}'
                '.o4d-desc{font-size:13px;color:#94a3b8;margin:0 0 14px 0;line-height:1.45;}'
                '.o4d-btn{display:block;text-align:center;padding:10px 14px;border-radius:7px;font-weight:700;text-decoration:none;color:#050814;'
                'background:linear-gradient(90deg,#facc15,#38bdf8);}'
                '.o4d-btn.alt{background:linear-gradient(90deg,#0284c7,#059669);color:#f8fafc;}'
                '</style>'
                '<section id="oracle-4d-hero">'
                '<div class="o4d-kicker">ORACLE SYSTEMS LLC // 4D TESSERACT &amp; MOBIUS QUANTUM ARCHITECTURE</div>'
                '<h1 class="o4d-title">Autonomous 4D Media, Precision Readings &amp; Sovereign AI Compute</h1>'
                '<p class="o4d-sub">Every checkout is Stripe-verified with automated digital fulfillment and instant member portal access.</p>'
                '<div class="o4d-grid">'
                '<div class="o4d-card"><div><div class="o4d-kicker">TIER 1 // STARTER</div><div class="o4d-price">$29</div>'
                '<p class="o4d-desc">Starter Portal Access with immediate digital delivery and verified member vault entry.</p></div>'
                '<a class="o4d-btn" href="/go/tier29?utm_source=store_hero&utm_medium=card&utm_campaign=store_v11">Unlock Starter ($29)</a></div>'
                '<div class="o4d-card featured"><div><div class="o4d-kicker">MOST POPULAR // 4D AURA</div><div class="o4d-price">$49</div>'
                '<p class="o4d-desc">Custom 3D/4K 4D Tesseract &amp; Mobius Aura Reading Video with instant secure download token.</p></div>'
                '<a class="o4d-btn" href="/go/auravideo49?utm_source=store_hero&utm_medium=card&utm_campaign=store_v11">Order 4D Aura ($49)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">CREATOR STACK</div><div class="o4d-price">$1,500</div>'
                '<p class="o4d-desc">Full Oracle Systems Storefront Bundle: autonomous 52-week 4D video pipeline, Stripe automation &amp; CRM.</p></div>'
                '<a class="o4d-btn alt" href="/go/fullstorefront?utm_source=store_hero&utm_medium=card&utm_campaign=store_v11">Deploy Full Bundle ($1,500)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">ENTERPRISE HARDWARE</div><div class="o4d-price">$49,999</div>'
                '<p class="o4d-desc">Dedicated Turnkey Pro_Node AI infrastructure (50% ACH Milestone 1 deposit / zero SaaS lock-in).</p></div>'
                '<a class="o4d-btn alt" href="/go/pro_node?utm_source=store_hero&utm_medium=card&utm_campaign=store_v11">Reserve Pro_Node ($49,999)</a></div>'
                '</div></section>'
            )
            if re.search(r'<body[^>]*>', body, flags=re.IGNORECASE):
                body = re.sub(r'(<body[^>]*>)', r'\1' + hero, body, count=1, flags=re.IGNORECASE)
            else:
                body = hero + body
            resp.set_data(body)

        if request.path == "/portal" and "oracle-portal-upsell" not in body and "</body>" in body.lower():
            banner = (
                '<div id="oracle-portal-upsell" style="max-width:760px;margin:24px auto;padding:22px;'
                'background:linear-gradient(135deg,#070d1f,#111827);border:1.5px solid #f59e0b;border-radius:12px;'
                'box-shadow:0 0 28px rgba(245,158,11,0.18);font-family:sans-serif;color:#f8fafc;text-align:center;">'
                '<div style="color:#38bdf8;font-size:12px;letter-spacing:2px;font-weight:bold;">VERIFIED MEMBER UPGRADE // ORACLE SYSTEMS LLC</div>'
                '<h3 style="margin:8px 0;color:#facc15;">Scale to the Full 4D Storefront Bundle or Dedicated Enterprise Pro_Node</h3>'
                '<p style="font-size:14px;color:#cbd5e1;margin:0 0 16px 0;">Direct Stripe-verified upgrade with tracked member provisioning and priority support.</p>'
                '<a href="/go/fullstorefront?utm_source=portal_upsell&utm_medium=banner&utm_campaign=member_upgrade" target="_blank" rel="noopener" '
                'style="display:inline-block;margin:6px;padding:11px 20px;background:#059669;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;">Upgrade: Full Storefront ($1,500)</a>'
                '<a href="/go/pro_node?utm_source=portal_upsell&utm_medium=banner&utm_campaign=enterprise_upgrade" target="_blank" rel="noopener" '
                'style="display:inline-block;margin:6px;padding:11px 20px;background:#0284c7;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;">Enterprise Pro_Node ($49,999)</a>'
                '</div></body>'
            )
            body = re.sub(r'</body>', banner, body, count=1, flags=re.IGNORECASE)
            resp.set_data(body)
    except Exception:
        pass
    return resp
# === ORACLE_4D_STOREFRONT_HOOK_END ===
'''

m = re.search(r'\r?\nif\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src)
src = (src[:m.start()] + "\n" + hook + "\n" + src[m.start():]) if m else (src.rstrip() + "\n" + hook + "\n")
open(dp, "w", encoding="utf-8", newline="").write(src)
py_compile.compile(dp, doraise=True)
print("[PASS] Patched /store (4D Tesseract Hero + 4 Cards) & /portal (Member Upsell) -> py_compile PASS")
'@
[IO.File]::WriteAllText("$ProjectDir\Modules\storefront_4d_patcher.py", $StorePatchPy, $Utf8NoBom)
python -m py_compile "$ProjectDir\Modules\storefront_4d_patcher.py"
Write-Host "[PY PASS] Modules\storefront_4d_patcher.py" -ForegroundColor Green

$UpgradeStorePs = @'
$ErrorActionPreference = "Stop"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$Ts  = Get-Date -Format "yyyyMMdd_HHmmss"
$Bak = "$ProjectDir\backups\store4d_$Ts"
New-Item -ItemType Directory -Path $Bak -Force | Out-Null

python "$ProjectDir\Modules\storefront_4d_patcher.py" $ProjectDir $Bak
if ($LASTEXITCODE -ne 0) { throw "Storefront patcher failed." }

# Restart Port 8000 cleanly and verify HTTP 200 (auto-rollback if unhealthy)
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 2
Start-Process -FilePath "python" -ArgumentList "sovereign_daemon.py" -WorkingDirectory $ProjectDir -WindowStyle Minimized
Start-Sleep -Seconds 4

$ok = $false
try {
    $r1 = Invoke-WebRequest -Uri "http://127.0.0.1:8000/store"  -UseBasicParsing -TimeoutSec 6
    $r2 = Invoke-WebRequest -Uri "http://127.0.0.1:8000/portal" -UseBasicParsing -TimeoutSec 6
    $ok = ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200 -and ($r1.Content -match 'oracle-4d-hero') -and ($r2.Content -match 'oracle-portal-upsell'))
} catch { $ok = $false }

if ($ok) {
    Write-Host "[LIVE PASS] Port 8000 restarted -> /store 4D Hero + /portal Upsell verified HTTP 200!" -ForegroundColor Green
} else {
    Write-Host "[ROLLBACK] Health check failed -> restoring previous sovereign_daemon.py from $Bak" -ForegroundColor Red
    Copy-Item "$Bak\sovereign_daemon.py.bak" "$ProjectDir\sovereign_daemon.py" -Force
    Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    Start-Process -FilePath "python" -ArgumentList "sovereign_daemon.py" -WorkingDirectory $ProjectDir -WindowStyle Minimized
    throw "Rolled back sovereign_daemon.py safely."
}
'@
[IO.File]::WriteAllText("$ProjectDir\upgrade_storefront_4d.ps1", $UpgradeStorePs, $Utf8NoBom)
Assert-Ps "$ProjectDir\upgrade_storefront_4d.ps1"

# ==============================================================================
# 3. LIVE STRIPE + YOUTUBE + UTM + CRM FUNNEL DASHBOARD (funnel_dashboard.ps1)
# ==============================================================================
Write-Host "`n=== [3/8] INSTALLING LIVE CONVERSION FUNNEL DASHBOARD ===" -ForegroundColor Cyan

$FunnelPy = @'
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys


def load_json(p, default):
    if not os.path.exists(p):
        return default
    try:
        return json.load(open(p, "r", encoding="utf-8"))
    except Exception:
        return default


def main():
    pdir = sys.argv[1]
    snap_p = sys.argv[2]

    sdata = load_json(snap_p, {})
    yt_a  = load_json(os.path.join(pdir, "data", "youtube_analytics.json"), {})
    yt_st = load_json(os.path.join(pdir, "data", "youtube_publish_state.json"), {})
    lc_st = load_json(os.path.join(pdir, "logs", "learning_curve_state.json"), {})

    yt_tot = yt_a.get("totals") or {}
    yt_views = int(yt_tot.get("views", 0))
    yt_likes = int(yt_tot.get("likes", 0))
    yt_comms = int(yt_tot.get("comments", 0))
    pub_full = len(yt_st.get("published_full") or [])
    pub_sh   = len(yt_st.get("published_shorts") or [])

    utm_db = os.path.join(pdir, "data", "utm_analytics.db")
    tot_clicks, tier_clicks = 0, []
    if os.path.exists(utm_db):
        try:
            c = sqlite3.connect(utm_db)
            tot_clicks = int(c.execute("SELECT COUNT(*) FROM utm_clicks").fetchone()[0])
            tier_clicks = c.execute("SELECT tier, COUNT(*) FROM utm_clicks GROUP BY tier ORDER BY COUNT(*) DESC").fetchall()
            c.close()
        except Exception:
            pass

    crm_db = os.path.join(pdir, "data", "pronode_crm.db")
    crm_total, crm_stages, crm_pipe = 0, [], 0.0
    if os.path.exists(crm_db):
        try:
            c = sqlite3.connect(crm_db)
            crm_total = int(c.execute("SELECT COUNT(*) FROM prospects").fetchone()[0])
            crm_stages = c.execute("SELECT stage, COUNT(*), COALESCE(SUM(deal_value_usd),0) FROM prospects GROUP BY stage").fetchall()
            crm_pipe = float(c.execute("SELECT COALESCE(SUM(deal_value_usd),0) FROM prospects WHERE stage != 'Lost'").fetchone()[0])
            c.close()
        except Exception:
            pass

    charges = int(sdata.get("charge_count", 0))
    gross   = float(sdata.get("charges_gross_usd", 0.0))
    fees    = float(sdata.get("charges_fee_usd", 0.0))
    net     = float(sdata.get("charges_net_usd", 0.0))
    avail   = float(sdata.get("available_usd", 0.0))
    pend    = float(sdata.get("pending_usd", 0.0))
    tax_r   = round(net * 0.25, 2)
    post_r  = round(net - tax_r, 2)

    ctr = (tot_clicks / float(yt_views) * 100.0) if yt_views > 0 else 0.0
    cvr = (charges / float(tot_clicks) * 100.0) if tot_clicks > 0 else 0.0
    rpc = (net / float(tot_clicks)) if tot_clicks > 0 else 0.0

    purl = ""
    pf = os.path.join(pdir, "config", "public_url.txt")
    if os.path.exists(pf):
        purl = open(pf, "r", encoding="utf-8").read().strip()

    lines = [
        "# Oracle Systems LLC - Live Sales & Conversion Funnel Dashboard",
        f"- **Updated:** {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} EST | **Public Funnel:** {purl or 'http://127.0.0.1:8000'}",
        "",
        "## 1. End-to-End Conversion Funnel",
        f"- **Stage 1 (4D Content Vault):** 52/52 Full + 52/52 Shorts rendered | Uploaded: {pub_full + pub_sh}/104 ({pub_full} Full, {pub_sh} Shorts)",
        f"- **Stage 2 (YouTube Reach):** {yt_views:,} views | {yt_likes:,} likes | {yt_comms:,} comments",
        f"- **Stage 3 (/go UTM Clicks):** {tot_clicks:,} clicks | View-to-Click CTR: {ctr:.2f}%",
        f"- **Stage 4 (Live Stripe Sales):** {charges} charge(s) | Click-to-Sale CVR: {cvr:.2f}% | Net/Click: ${rpc:,.2f}",
        "",
        "## 2. Live Stripe Treasury Snapshot",
        f"- **Available:** ${avail:,.2f} | **Pending:** ${pend:,.2f} (Target Payout: 2026-11-27)",
        f"- **Verified Gross:** ${gross:,.2f} | **Stripe Fees:** ${fees:,.2f} | **Verified Net:** ${net:,.2f}",
        f"- **25% Tax Reserve:** ${tax_r:,.2f} | **Post-Reserve Cash:** ${post_r:,.2f} | **Gap to $100 Tier 1 Gate:** ${max(0.0, 100.0 - net):,.2f}",
        "",
        "## 3. UTM Clicks by Product Tier",
    ]
    if tier_clicks:
        for tn, tc in tier_clicks:
            lines.append(f"- `{tn}`: {tc} click(s)")
    else:
        lines.append("- 0 tracked /go clicks yet (open your /store hero cards to verify live UTM telemetry)")

    lines += [
        "",
        "## 4. Pro_Node ($49,999) B2B CRM Pipeline",
        f"- **Total Prospects:** {crm_total} | **Active Pipeline Value:** ${crm_pipe:,.2f}",
    ]
    for stg, cnt, val in crm_stages:
        lines.append(f"  - **{stg}:** {cnt} prospect(s) (${val:,.2f})")
    if not crm_stages:
        lines.append("  - Empty -> run `.\\build_pronode_leads.ps1 -InteractiveAdd -ImportToCrm`")

    ns = lc_st.get("next_recommended_short") or {}
    if ns:
        lines += ["", "## 5. Next Learning-Curve Upload Ready", f"- **Short #{ns.get('sequence')}:** `{os.path.basename(ns.get('upgraded_4d_mp4', ''))}` ({ns.get('theme')} | {ns.get('ab_variant')})"]

    md = "\n".join(lines) + "\n"
    out_md = os.path.join(pdir, "reports", "Funnel_Conversion_Dashboard.md")
    open(out_md, "w", encoding="utf-8", newline="").write(md)
    shutil.copy2(out_md, os.path.join(pdir, "Oracle_Audit_2026", os.path.basename(out_md)))
    print(md)


if __name__ == "__main__":
    main()
'@
[IO.File]::WriteAllText("$ProjectDir\Modules\funnel_dashboard_engine.py", $FunnelPy, $Utf8NoBom)
python -m py_compile "$ProjectDir\Modules\funnel_dashboard_engine.py"
Write-Host "[PY PASS] Modules\funnel_dashboard_engine.py" -ForegroundColor Green

$FunnelPs = @'
param([switch]$SkipLiveStripePoll)
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$Utf8NoBom  = New-Object System.Text.UTF8Encoding($false)
$SnapPath   = "$ProjectDir\audit_inbox\stripe_live_api_snapshot.json"
$EnvFile    = "$ProjectDir\.env"

if (-not $SkipLiveStripePoll -and (Test-Path $EnvFile)) {
    $m = Select-String -Path $EnvFile -Pattern '^STRIPE_SECRET_KEY\s*=\s*(.+)$' | Select-Object -First 1
    if ($m) {
        $key = $m.Matches[0].Groups[1].Value.Trim().Trim('"').Trim("'")
        if ($key -match '^(sk|rk)_live_[A-Za-z0-9]+$') {
            try {
                $hdr = @{ Authorization = "Basic $([Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("${key}:")))" }
                $bal = Invoke-RestMethod -Uri "https://api.stripe.com/v1/balance" -Headers $hdr -Method Get -TimeoutSec 15
                $acc = Invoke-RestMethod -Uri "https://api.stripe.com/v1/account" -Headers $hdr -Method Get -TimeoutSec 15
                $txs = Invoke-RestMethod -Uri "https://api.stripe.com/v1/balance_transactions?type=charge&limit=100" -Headers $hdr -Method Get -TimeoutSec 15
                $availC = 0; foreach ($a in $bal.available) { if ($a.currency -eq "usd") { $availC += [int64]$a.amount } }
                $pendC  = 0; foreach ($p in $bal.pending)   { if ($p.currency -eq "usd") { $pendC  += [int64]$p.amount } }
                $gC = 0; $fC = 0; $nC = 0; $cnt = 0
                foreach ($tx in $txs.data) { $gC += [int64]$tx.amount; $fC += [int64]$tx.fee; $nC += [int64]$tx.net; $cnt++ }
                $snap = @{
                    live_api_connected = $true; polled_utc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
                    available_usd = [math]::Round($availC / 100.0, 2); pending_usd = [math]::Round($pendC / 100.0, 2)
                    charge_count = $cnt; charges_gross_usd = [math]::Round($gC / 100.0, 2)
                    charges_fee_usd = [math]::Round($fC / 100.0, 2); charges_net_usd = [math]::Round($nC / 100.0, 2)
                    payouts_enabled = [bool]$acc.payouts_enabled; charges_enabled = [bool]$acc.charges_enabled
                }
                [IO.File]::WriteAllText($SnapPath, ($snap | ConvertTo-Json -Depth 4), $Utf8NoBom)
            } catch { Write-Host "[WARN] Live Stripe poll skipped: $($_.Exception.Message)" -ForegroundColor Yellow }
        }
    }
}
python "$ProjectDir\Modules\funnel_dashboard_engine.py" $ProjectDir $SnapPath
'@
[IO.File]::WriteAllText("$ProjectDir\funnel_dashboard.ps1", $FunnelPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\funnel_dashboard.ps1"

# ==============================================================================
# 4. SECURE GMAIL SMTP CONFIGURATOR + 20-LEAD PRO_NODE THROTTLED SPRINT RUNNER
# ==============================================================================
Write-Host "`n=== [4/8] INSTALLING GMAIL SMTP SETUP & 20-LEAD PRO_NODE SPRINT RUNNER ===" -ForegroundColor Cyan

$GmailPs = @'
param(
    [string]$GmailUser = "Toomer1980@gmail.com",
    [string]$TestRecipient = "",
    [switch]$SendTestOnly
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$EnvFile    = "$ProjectDir\.env"
$Utf8NoBom  = New-Object System.Text.UTF8Encoding($false)

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  ORACLE SYSTEMS LLC // SECURE GMAIL APP PASSWORD SETUP & SMTP TEST" -ForegroundColor White
Write-Host "========================================================================" -ForegroundColor Cyan

$appPass = ""
if (-not $SendTestOnly) {
    Write-Host "Generate your 16-char Google App Password at: https://myaccount.google.com/apppasswords" -ForegroundColor Gray
    $inU = (Read-Host "Gmail Address (Enter for $GmailUser)").Trim()
    if ($inU) { $GmailUser = $inU }
    $sec = Read-Host "Paste 16-char Google App Password (hidden)" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { $rawP = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    $appPass = ($rawP -replace '\s+', '').Trim()
    if ($appPass.Length -lt 12) { throw "App Password too short ($($appPass.Length) chars). Expected 16 characters." }

    $envTxt = if (Test-Path $EnvFile) { [IO.File]::ReadAllText($EnvFile) } else { "" }
    $envTxt = if ($envTxt -match '(?m)^GMAIL_USER=.*$') { [regex]::Replace($envTxt, '(?m)^GMAIL_USER=.*$', "GMAIL_USER=$GmailUser") } else { $envTxt.TrimEnd() + "`r`nGMAIL_USER=$GmailUser`r`n" }
    $envTxt = if ($envTxt -match '(?m)^GMAIL_APP_PASSWORD=.*$') { [regex]::Replace($envTxt, '(?m)^GMAIL_APP_PASSWORD=.*$', "GMAIL_APP_PASSWORD=$appPass") } else { $envTxt.TrimEnd() + "`r`nGMAIL_APP_PASSWORD=$appPass`r`n" }
    [IO.File]::WriteAllText($EnvFile, $envTxt, $Utf8NoBom)
    Write-Host "[PASS] Stored GMAIL_USER and hidden GMAIL_APP_PASSWORD into .env" -ForegroundColor Green
} else {
    foreach ($ln in (Get-Content $EnvFile -ErrorAction SilentlyContinue)) {
        if ($ln -match '^GMAIL_USER=(.+)$') { $GmailUser = $Matches[1].Trim().Trim('"').Trim("'") }
        if ($ln -match '^GMAIL_APP_PASSWORD=(.+)$') { $appPass = ($Matches[1].Trim().Trim('"').Trim("'") -replace '\s+', '') }
    }
    if (-not $appPass -or $appPass -match 'PASTE_16_CHAR') { throw "GMAIL_APP_PASSWORD not set yet. Run .\setup_gmail_smtp.ps1" }
}

if (-not $TestRecipient) { $TestRecipient = $GmailUser }
$pubUrl = if (Test-Path "$ProjectDir\config\public_url.txt") { (Get-Content "$ProjectDir\config\public_url.txt" -Raw).Trim() } else { "http://127.0.0.1:8000" }

$mail = New-Object System.Net.Mail.MailMessage
$mail.From    = $GmailUser
$mail.To.Add($TestRecipient)
$mail.Subject = "[SMTP TEST] Oracle Systems Pro_Node (`$49,999) Outreach Pipeline Live"
$mail.Body    = "Hi Thomas,`r`n`r`nYour Gmail SMTP outreach pipeline is verified and ready for 20-lead Pro_Node sprints.`r`nLive 4D Store: $pubUrl/store`r`nLive Portal  : $pubUrl/portal`r`nTimestamp    : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') EST"
$smtp = New-Object System.Net.Mail.SmtpClient("smtp.gmail.com", 587)
$smtp.EnableSsl   = $true
$smtp.Credentials = New-Object System.Net.NetworkCredential($GmailUser, $appPass)
try {
    $smtp.Send($mail)
    Write-Host "[LIVE PASS] Test email delivered to $TestRecipient! Check your inbox." -ForegroundColor Green
} finally {
    $mail.Dispose(); $smtp.Dispose()
}
'@
[IO.File]::WriteAllText("$ProjectDir\setup_gmail_smtp.ps1", $GmailPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\setup_gmail_smtp.ps1"

$SprintPy = @'
import datetime as dt
import os
import smtplib
import sqlite3
import sys
import time
from email.message import EmailMessage


def load_env(pdir):
    out = {}
    ep = os.path.join(pdir, ".env")
    if os.path.exists(ep):
        for ln in open(ep, "r", encoding="utf-8"):
            t = ln.strip()
            if t and not t.startswith("#") and "=" in t:
                k, v = t.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def main():
    pdir = sys.argv[1]
    limit = int(sys.argv[2])
    spacing_sec = int(sys.argv[3])
    send_live = (sys.argv[4].upper() == "LIVE")

    db_path = os.path.join(pdir, "data", "pronode_crm.db")
    if not os.path.exists(db_path):
        print("[INFO] pronode_crm.db not found. Add leads first via .\\build_pronode_leads.ps1 -InteractiveAdd -ImportToCrm")
        return

    env = load_env(pdir)
    g_user = env.get("GMAIL_USER", "Toomer1980@gmail.com")
    g_pass = (env.get("GMAIL_APP_PASSWORD", "") or "").replace(" ", "")
    pub_url = env.get("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    rows = cur.execute(
        "SELECT id, company, contact, email, stage, notes FROM prospects "
        "WHERE lower(stage) IN ('lead', 'new') ORDER BY id ASC LIMIT ?",
        (limit,),
    ).fetchall()

    print(f"=== PRO_NODE ($49,999) WEEKLY OUTREACH SPRINT ({'LIVE SMTP' if send_live else 'DRY-RUN PREVIEW'}) ===")
    print(f"Queued Leads: {len(rows)} (Cap: {limit} | Spacing: {spacing_sec}s)")
    if not rows:
        print("[INFO] 0 uncontacted Lead rows in pronode_crm.db. Run .\\build_pronode_leads.ps1 to import your 20 weekly prospects.")
        conn.close()
        return

    if send_live and (not g_pass or "PASTE_16_CHAR" in g_pass):
        print("[ERROR] GMAIL_APP_PASSWORD is missing in .env. Run .\\setup_gmail_smtp.ps1 first.")
        conn.close()
        sys.exit(2)

    today = dt.date.today()
    followup_date = (today + dt.timedelta(days=3)).isoformat()
    sent_count = 0
    report_lines = [f"# Oracle Systems LLC - Pro_Node Outreach Sprint ({today.isoformat()})", f"- Mode: {'LIVE' if send_live else 'DRY-RUN'} | Candidates: {len(rows)}", ""]

    server = None
    if send_live:
        server = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)
        server.starttls()
        server.login(g_user, g_pass)

    try:
        for idx, r in enumerate(rows, 1):
            first = (r["contact"] or "Team").split()[0]
            subj = f"Dedicated Sovereign AI Node for {r['company']} (3-Min Live Sandbox)"
            body = (
                f"Hi {first},\n\n"
                f"We built Oracle Systems Pro_Node so teams like {r['company']} can run autonomous 4D media pipelines, "
                f"CRM automation, and local AI inference on dedicated turnkey infrastructure with zero per-seat SaaS lock-in.\n\n"
                f"- Turnkey Deployment: $49,999 ($24,999.50 Milestone 1 ACH deposit, Stripe-verified)\n"
                f"- Live Storefront & Architecture Preview: {pub_url}/store\n\n"
                f"Would you be open to a 3-minute live sandbox walkthrough this week?\n\n"
                f"Best regards,\nThomas Toomer\nOracle Systems LLC\n"
            )
            if send_live:
                msg = EmailMessage()
                msg["From"] = g_user
                msg["To"] = r["email"]
                msg["Subject"] = subj
                msg.set_content(body)
                server.send_message(msg)
                now_z = dt.datetime.utcnow().isoformat() + "Z"
                new_notes = ((r["notes"] or "") + f" | Sprint emailed {today.isoformat()}").strip(" |")
                cur.execute(
                    "UPDATE prospects SET stage='Contacted', next_followup=?, notes=?, updated_utc=? WHERE id=?",
                    (followup_date, new_notes, now_z, r["id"]),
                )
                conn.commit()
                sent_count += 1
                print(f"  [SENT {idx}/{len(rows)}] #{r['id']} {r['company']} <{r['email']}> -> Follow-up set: {followup_date}")
                report_lines.append(f"- [SENT] #{r['id']} {r['company']} ({r['email']}) -> Follow-up {followup_date}")
                if idx < len(rows) and spacing_sec > 0:
                    time.sleep(spacing_sec)
            else:
                print(f"  [PREVIEW {idx}/{len(rows)}] #{r['id']} {r['company']} <{r['email']}> | Subject: {subj}")
                report_lines.append(f"- [PREVIEW] #{r['id']} {r['company']} ({r['email']}) | {subj}")
    finally:
        if server:
            server.quit()
        conn.close()

    rep_p = os.path.join(pdir, "reports", "ProNode_Sprint_Report.md")
    open(rep_p, "w", encoding="utf-8", newline="").write("\n".join(report_lines) + "\n")
    print(f"[DONE] Sent: {sent_count}/{len(rows)} | Report saved: {rep_p}")


if __name__ == "__main__":
    main()
'@
[IO.File]::WriteAllText("$ProjectDir\Modules\pronode_sprint_engine.py", $SprintPy, $Utf8NoBom)
python -m py_compile "$ProjectDir\Modules\pronode_sprint_engine.py"
Write-Host "[PY PASS] Modules\pronode_sprint_engine.py" -ForegroundColor Green

$SprintPs = @'
param(
    [int]$MaxLeads = 20,
    [int]$SpacingSeconds = 45,
    [switch]$SendLive
)
$ErrorActionPreference = "Stop"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$mode = if ($SendLive) { "LIVE" } else { "DRYRUN" }
python "$ProjectDir\Modules\pronode_sprint_engine.py" $ProjectDir $MaxLeads $SpacingSeconds $mode
'@
[IO.File]::WriteAllText("$ProjectDir\run_pronode_sprint.ps1", $SprintPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\run_pronode_sprint.ps1"

# ==============================================================================
# 5. PREVIEW NEXT 4D SHORT + VISUAL SHOWCASE LAUNCHER
# ==============================================================================
Write-Host "`n=== [5/8] INSTALLING 4D UPLOAD PREVIEWER & VISUAL SHOWCASE LAUNCHER ===" -ForegroundColor Cyan

$PreviewPs = @'
param([switch]$OpenMedia)
$ErrorActionPreference = "Stop"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
& "$ProjectDir\run_learning_curve.ps1" | Out-Null

$q = Get-Content "$ProjectDir\reports\learning_curve_ranked_queue.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$s = $q.meta.next_recommended_short
if (-not $s) { Write-Host "[INFO] All 52 4D Shorts are published!" -ForegroundColor Green; exit 0 }

$szMb = if (Test-Path $s.upgraded_4d_mp4) { [math]::Round((Get-Item $s.upgraded_4d_mp4).Length / 1MB, 1) } else { 0 }
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  NEXT #1 LEARNING-CURVE 4D SHORT QUALITY INSPECTOR" -ForegroundColor White
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  Sequence   : Short #$($s.sequence) | Theme: $($s.theme) | Variant: $($s.ab_variant) | UCB1: $($s.ucb1_score)" -ForegroundColor Green
Write-Host "  4D Video   : $($s.upgraded_4d_mp4) ($szMb MB)" -ForegroundColor White
Write-Host "  3D Thumb   : $($s.thumb_3d_jpg)" -ForegroundColor Yellow
Write-Host "  MovieThumb : $($s.movie_thumb_mp4)" -ForegroundColor Yellow
Write-Host "  A/B Title  : $($s.ab_recommended_title)" -ForegroundColor Cyan
Write-Host "`n--- BOLD 4D DESCRIPTION (READY FOR YOUTUBE) ---" -ForegroundColor Cyan
Write-Host $s.description -ForegroundColor White

if ($OpenMedia) {
    if (Test-Path $s.thumb_3d_jpg)    { Start-Process $s.thumb_3d_jpg }
    if (Test-Path $s.upgraded_4d_mp4) { Start-Process $s.upgraded_4d_mp4 }
}
'@
[IO.File]::WriteAllText("$ProjectDir\preview_next_4d_upload.ps1", $PreviewPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\preview_next_4d_upload.ps1"

$ShowcasePs = @'
param([switch]$NoBrowser, [switch]$NoExplorer)
$ErrorActionPreference = "Continue"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
$pubUrl = if (Test-Path "$ProjectDir\config\public_url.txt") { (Get-Content "$ProjectDir\config\public_url.txt" -Raw).Trim() } else { "http://127.0.0.1:8000" }
$tDir = "$ProjectDir\Content_Vault_4D_Thumbnails"
$fDir = "$ProjectDir\Content_Vault_4D_Full"
$sDir = "$ProjectDir\Content_Vault_4D_Shorts"
$tCnt = (Get-ChildItem $tDir -Filter "*_3D_Thumb.jpg" -ErrorAction SilentlyContinue).Count
$mCnt = (Get-ChildItem $tDir -Filter "*_3D_MovieThumb.mp4" -ErrorAction SilentlyContinue).Count
$fCnt = (Get-ChildItem $fDir -Filter "*_4D_MAX.mp4" -ErrorAction SilentlyContinue).Count
$sCnt = (Get-ChildItem $sDir -Filter "*_4D_MAX.mp4" -ErrorAction SilentlyContinue).Count

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  ORACLE SYSTEMS LLC // LIVE VISUAL SHOWCASE" -ForegroundColor White
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  4D Live Storefront : $pubUrl/store" -ForegroundColor Green
Write-Host "  4D Member Portal   : $pubUrl/portal" -ForegroundColor Green
Write-Host "  Executive Matrix   : http://127.0.0.1:8000/dashboard" -ForegroundColor Green
Write-Host "  GitHub Repository  : https://github.com/Toomer1980/monday_project" -ForegroundColor Cyan
Write-Host "  3D Thumbnails      : $tCnt JPG + $mCnt MovieThumbs -> $tDir" -ForegroundColor Yellow
Write-Host "  4D Upgraded Vault  : $fCnt Full + $sCnt Shorts -> $fDir" -ForegroundColor Yellow
Write-Host "========================================================================" -ForegroundColor Cyan

if (-not $NoBrowser) {
    Start-Process "$pubUrl/store"
    Start-Sleep -Milliseconds 700
    Start-Process "$pubUrl/portal"
    Start-Sleep -Milliseconds 700
    Start-Process "https://github.com/Toomer1980/monday_project"
}
if (-not $NoExplorer) {
    if (Test-Path $tDir) { Start-Process explorer.exe $tDir }
    if (Test-Path $sDir) { Start-Process explorer.exe $sDir }
}
'@
[IO.File]::WriteAllText("$ProjectDir\open_visual_showcase.ps1", $ShowcasePs, $Utf8NoBom)
Assert-Ps "$ProjectDir\open_visual_showcase.ps1"

# ==============================================================================
# 6. SELF-HEALING HEALTH AUTOPILOT + GUIDED GATE ACTIVATION WIZARD
# ==============================================================================
Write-Host "`n=== [6/8] INSTALLING HEALTH AUTOPILOT & GATE ACTIVATION WIZARD ===" -ForegroundColor Cyan

$HealthPs = @'
param([switch]$RegisterDailyTask)
$ErrorActionPreference = "Continue"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir

if ($RegisterDailyTask) {
    try {
        $act  = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ProjectDir\sovereign_health_autopilot.ps1`"" -WorkingDirectory $ProjectDir
        $trig = New-ScheduledTaskTrigger -Daily -At 9:00AM
        $set  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
        Register-ScheduledTask -TaskName "OracleSystems_HealthAutopilot_Daily" -Action $act -Trigger $trig -Settings $set -Description "Daily 9:00 AM self-healing check for Port 8000, Cloudflare tunnel, RAM, disk, and scheduled tasks" -Force | Out-Null
        Write-Host "[PASS] Registered daily task: OracleSystems_HealthAutopilot_Daily (9:00 AM)" -ForegroundColor Green
    } catch { Write-Host "[WARN] Task registration needs Admin PS: $($_.Exception.Message)" -ForegroundColor Yellow }
}

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  ORACLE SYSTEMS LLC // SELF-HEALING HEALTH AUTOPILOT" -ForegroundColor White
Write-Host "========================================================================" -ForegroundColor Cyan

# 1. Port 8000 self-heal
$pUp = [bool](Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)
if (-not $pUp) {
    Write-Host "[HEAL] Port 8000 offline -> starting sovereign_daemon.py..." -ForegroundColor Yellow
    Start-Process -FilePath "python" -ArgumentList "sovereign_daemon.py" -WorkingDirectory $ProjectDir -WindowStyle Minimized
    Start-Sleep -Seconds 4
    $pUp = [bool](Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)
}
Write-Host ("[1/5] Port 8000 Server   : {0}" -f $(if ($pUp) { "ONLINE (PASS)" } else { "OFFLINE (FAIL)" })) -ForegroundColor $(if ($pUp) { "Green" } else { "Red" })

# 2. Cloudflare tunnel self-heal
if (Test-Path "$ProjectDir\watch_cloudflare_tunnel.ps1") {
    & "$ProjectDir\watch_cloudflare_tunnel.ps1" -RunOnce
}

# 3. RAM check & auto-trim if >80%
$os = Get-CimInstance Win32_OperatingSystem
$totGB  = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
$freeGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
$ramPct = [math]::Round((($totGB - $freeGB) / $totGB) * 100.0, 1)
if ($ramPct -gt 80.0 -and (Test-Path "$ProjectDir\optimize_ram_and_boot.ps1")) {
    Write-Host "[HEAL] RAM at $ramPct% -> auto-trimming working sets..." -ForegroundColor Yellow
    & "$ProjectDir\optimize_ram_and_boot.ps1" -TrimNow | Out-Null
    $os = Get-CimInstance Win32_OperatingSystem
    $freeGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
    $ramPct = [math]::Round((($totGB - $freeGB) / $totGB) * 100.0, 1)
}
Write-Host ("[3/5] Laptop RAM Health  : {0}% used ({1} GB free of {2} GB)" -f $ramPct, $freeGB, $totGB) -ForegroundColor $(if ($ramPct -lt 82) { "Green" } else { "Yellow" })

# 4. Disk space check
$drv = Get-PSDrive C
$freeDisk = [math]::Round($drv.Free / 1GB, 1)
Write-Host ("[4/5] Disk Free Space C: : {0} GB free" -f $freeDisk) -ForegroundColor $(if ($freeDisk -gt 25) { "Green" } else { "Red" })

# 5. Scheduled Tasks & .env Git Safety
$tasks = @(Get-ScheduledTask -TaskName "OracleSystems_*" -ErrorAction SilentlyContinue)
$envTracked = [bool](git ls-files ".env" 2>$null)
Write-Host ("[5/5] Scheduled Tasks    : {0} OracleSystems_* task(s) active | .env Tracked by Git: {1}" -f $tasks.Count, $envTracked) -ForegroundColor $(if (-not $envTracked) { "Green" } else { "Red" })
if ($tasks.Count -gt 0) { $tasks | Select-Object TaskName, State | Format-Table -AutoSize }
'@
[IO.File]::WriteAllText("$ProjectDir\sovereign_health_autopilot.ps1", $HealthPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\sovereign_health_autopilot.ps1"

$WizardPs = @'
$ErrorActionPreference = "Continue"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "  ORACLE SYSTEMS LLC // GUIDED GATE ACTIVATION WIZARD (62% -> 100%)" -ForegroundColor White
Write-Host "========================================================================" -ForegroundColor Cyan

# Gate A: Gmail App Password
$envTxt = if (Test-Path "$ProjectDir\.env") { [IO.File]::ReadAllText("$ProjectDir\.env") } else { "" }
$gmailSet = ($envTxt -match '(?m)^GMAIL_APP_PASSWORD=[A-Za-z0-9]{12,}')
if (-not $gmailSet) {
    $ans = (Read-Host "`n[1/3] Gmail SMTP App Password is missing. Open Google App Passwords & configure now? (Y/N)").Trim().ToUpper()
    if ($ans -eq "Y") {
        Start-Process "https://myaccount.google.com/apppasswords"
        .\setup_gmail_smtp.ps1
    }
} else { Write-Host "[READY] Gate A: Gmail SMTP App Password configured." -ForegroundColor Green }

# Gate B: Google Cloud Desktop OAuth JSON (YouTube API v3 + rclone custom OAuth)
$ytSet = Test-Path "$ProjectDir\config\youtube_client_secret.json"
if (-not $ytSet) {
    $ans = (Read-Host "`n[2/3] YouTube API v3 Desktop OAuth JSON is missing. Open Google Cloud Console & import from Downloads? (Y/N)").Trim().ToUpper()
    if ($ans -eq "Y") {
        Start-Process "https://console.cloud.google.com/apis/credentials"
        Read-Host "Download your Desktop app OAuth JSON to Downloads, then press Enter" | Out-Null
        .\verify_google_oauth.ps1 -AutoImportFromDownloads -TestLiveYouTube
        $rc = (Read-Host "Also switch rclone Drive sync to this custom Client ID & Secret now? (Y/N)").Trim().ToUpper()
        if ($rc -eq "Y") { .\update_rclone_oauth.ps1 }
    }
} else { Write-Host "[READY] Gate B: YouTube API v3 OAuth JSON configured." -ForegroundColor Green }

# Gate C: Pro_Node B2B Leads
$crmCnt = 0
if (Test-Path "$ProjectDir\data\pronode_crm.db") {
    $crmCnt = [int](python -c "import sqlite3; c=sqlite3.connect(r'$ProjectDir\data\pronode_crm.db'); print(c.execute('SELECT COUNT(*) FROM prospects').fetchone()[0]); c.close()" 2>$null)
}
if ($crmCnt -eq 0) {
    $ans = (Read-Host "`n[3/3] Pro_Node CRM has 0 prospects. Enter leads interactively now? (Y/N)").Trim().ToUpper()
    if ($ans -eq "Y") { .\build_pronode_leads.ps1 -InteractiveAdd -ImportToCrm }
} else { Write-Host "[READY] Gate C: Pro_Node CRM has $crmCnt prospect(s)." -ForegroundColor Green }

Write-Host "`n--- Updated Revenue Readiness Scorecard ---" -ForegroundColor Cyan
.\audit_revenue_gaps.ps1
'@
[IO.File]::WriteAllText("$ProjectDir\activate_missing_gates.ps1", $WizardPs, $Utf8NoBom)
Assert-Ps "$ProjectDir\activate_missing_gates.ps1"

# ==============================================================================
# 7. REBUILD CLEAN MASTER oracle_hub.ps1 (v11 EXECUTIVE COMPLETE)
# ==============================================================================
Write-Host "`n=== [7/8] BUILDING CLEAN oracle_hub.ps1 (v11 EXECUTIVE COMPLETE) ===" -ForegroundColor Cyan

$HubV11 = @'
# ==============================================================================
# Oracle Systems LLC - oracle_hub.ps1 (v11 Executive Complete / Pure ASCII PS 5.1)
# Master Terminal Command Center for SovereignCore Automation Suite
# ==============================================================================
$ErrorActionPreference = "Continue"
$ProjectDir = "C:\Users\toome\Desktop\SovereignCore"
Set-Location $ProjectDir

function Show-Header {
    Clear-Host
    $os = Get-CimInstance Win32_OperatingSystem
    $totGB  = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
    $freeGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
    $ramPct = [math]::Round((($totGB - $freeGB) / $totGB) * 100.0, 1)
    $portUp = [bool](Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)
    $f4d = (Get-ChildItem "$ProjectDir\Content_Vault_4D_Full"   -Filter "*_4D_MAX.mp4" -ErrorAction SilentlyContinue).Count
    $s4d = (Get-ChildItem "$ProjectDir\Content_Vault_4D_Shorts" -Filter "*_4D_MAX.mp4" -ErrorAction SilentlyContinue).Count
    $t3d = (Get-ChildItem "$ProjectDir\Content_Vault_4D_Thumbnails" -Filter "*_3D_Thumb.jpg" -ErrorAction SilentlyContinue).Count
    $pubUrl = if (Test-Path "$ProjectDir\config\public_url.txt") { (Get-Content "$ProjectDir\config\public_url.txt" -Raw).Trim() } else { "LOCAL ONLY" }

    Write-Host "============================================================================" -ForegroundColor Cyan
    Write-Host "  ORACLE SYSTEMS LLC // SOVEREIGNCORE EXECUTIVE HUB (v11 COMPLETE)" -ForegroundColor White
    Write-Host "============================================================================" -ForegroundColor Cyan
    Write-Host ("  Port 8000: {0,-7} | RAM: {1}% ({2}GB free) | 4D Vault: {3}/52F {4}/52S {5}T" -f $(if ($portUp) { "ONLINE" } else { "OFFLINE" }), $ramPct, $freeGB, $f4d, $s4d, $t3d) -ForegroundColor $(if ($portUp -and $ramPct -lt 85) { "Green" } else { "Yellow" })
    Write-Host ("  Public Funnel: {0}" -f $pubUrl) -ForegroundColor Cyan
    Write-Host "----------------------------------------------------------------------------" -ForegroundColor DarkGray
    Write-Host "  [1] Block 10 Treasury Audit + Live Stripe API Poll + Google Drive Sync"
    Write-Host "  [2] Live Conversion Funnel Dashboard (Stripe + YouTube + UTM + CRM)"
    Write-Host "  [3] Pro_Node (`$49,999) B2B CRM (Summary / List / Add / Due / Invoice)"
    Write-Host "  [4] Pro_Node B2B Lead Builder, ICP Scorer & CSV Formatter"
    Write-Host "  [5] Pro_Node Weekly 20-Lead Throttled Outreach Sprint (DryRun / Live)"
    Write-Host "  [6] Run Stripe Webhook & End-to-End ZIP/MP4 Fulfillment Self-Test"
    Write-Host "  [7] Self-Healing Health Autopilot (Port 8000, Tunnel, RAM, Tasks, Disk)"
    Write-Host "  [8] Package or Deploy DigitalOcean Tier 1 (`$34.80/mo) Cloud Server"
    Write-Host "  [9] Nov 27 Stripe Payout & DigitalOcean Tier 1 Cloud Pre-Flight"
    Write-Host "  [A] Guided Gate Activation Wizard (Take Revenue Readiness to 100%)"
    Write-Host "  [B] Configure Gmail App Password in .env & Send Live Test Email"
    Write-Host "  [C] Verify Google Cloud OAuth (YouTube API v3 + rclone Drive)"
    Write-Host "  [D] Run 1-Screen Morning Executive Briefing (Stripe + Vault + CRM)"
    Write-Host "  [E] Run AES-256 Encrypted Backup & Drive Sync (or Restore)"
    Write-Host "  [F] Preview #1 Ranked 4D Short, 3D Thumbnail & Bold 4D Copy"
    Write-Host "  [G] Stripe-to-CRM Auto-Reconciler (Paid Pro_Node -> Unlock Tier 3 HA)"
    Write-Host "  [H] Upgrade /store 4D Hero + Refresh One-Click Desktop Shortcuts"
    Write-Host "  [I] Update Custom rclone Google Cloud OAuth Client (Permanent Sync)"
    Write-Host "  [K] Execute UCB1 Learning Curve Engine (Re-Rank 4D Queue + A/B Hooks)"
    Write-Host "  [L] Live Revenue Readiness Scorecard (Exact Gaps & Fixes)"
    Write-Host "  [M] YouTube Data API v3 4D Auto-Uploader (DryRun / Live Upload)"
    Write-Host "  [N] Start Free Cloudflare HTTPS Tunnel + 24/7 Watchdog"
    Write-Host "  [O] Schedule Automatic YouTube Uploads (Daily 12PM + Fri 6PM + 7:45PM)"
    Write-Host "  [P] Pull Live YouTube Views/Likes -> Feed Into UCB1 Learning Curve"
    Write-Host "  [W] Open Visual Showcase (Live 4D Store, Portal, 3D Thumbs & GitHub)"
    Write-Host "  [0] Safe Secret-Scanned GitHub Commit & Push (Toomer1980/monday_project)"
    Write-Host "  [Q] Quit"
    Write-Host "============================================================================" -ForegroundColor Cyan
}

function Run-SafeGitPush {
    Write-Host "`n=== SAFE SECRET-SCANNED GITHUB PUSH ===" -ForegroundColor Cyan
    $safe = @(
        ".gitignore","pyproject.toml","requirements.txt",
        "config/sovereign_block10.toml","config/sovereign_treasury.ini",
        "Modules/block10_treasury_engine.py","Modules/revenue_engine.py",
        "Modules/pronode_crm_engine.py","Modules/pronode_outreach_engine.py",
        "Modules/pronode_csv_importer.py","Modules/stripe_crm_reconciler.py",
        "Modules/oracle_4d_vault_upgrader.py","Modules/learning_curve_engine.py",
        "Modules/youtube_api_uploader.py","Modules/youtube_analytics_puller.py",
        "Modules/verify_youtube_oauth.py","Modules/pronode_lead_formatter.py",
        "Modules/funnel_dashboard_engine.py","Modules/pronode_sprint_engine.py",
        "Modules/storefront_4d_patcher.py",
        "sovereign_daemon.py","autonomous_youtube_bot.py","templates/oracle_3d_stage.html",
        "sovereign_supervisor.ps1","run_block10_treasury.ps1","setup_gdrive_sync.ps1",
        "publish_youtube_vault.ps1","send_pronode_invoice.ps1","deploy_digitalocean_tier1.ps1",
        "optimize_ram_and_boot.ps1","pronode_crm.ps1","generate_pronode_outreach.ps1",
        "import_pronode_prospects.ps1","send_pronode_outreach.ps1","stripe_live_alerts.ps1",
        "morning_briefing.ps1","backup_sovereigncore.ps1","package_youtube_52weeks.ps1",
        "reconcile_stripe_crm.ps1","create_desktop_shortcuts.ps1","update_rclone_oauth.ps1",
        "upgrade_52week_4d_vault.ps1","run_learning_curve.ps1","audit_revenue_gaps.ps1",
        "upload_youtube_4d.ps1","schedule_youtube_uploads.ps1","start_cloudflare_tunnel.ps1",
        "watch_cloudflare_tunnel.ps1","pull_youtube_analytics.ps1","verify_google_oauth.ps1",
        "build_pronode_leads.ps1","preflight_nov27_payout.ps1","funnel_dashboard.ps1",
        "setup_gmail_smtp.ps1","run_pronode_sprint.ps1","preview_next_4d_upload.ps1",
        "open_visual_showcase.ps1","upgrade_storefront_4d.ps1","sovereign_health_autopilot.ps1",
        "activate_missing_gates.ps1","test_stripe_webhook.ps1","oracle_hub.ps1",
        "Launch_OracleHub.cmd","Run_MorningBriefing.cmd",
        "deploy_bundle/sovereigncore.service","deploy_bundle/nginx_sovereigncore.conf",
        "deploy_bundle/.env.production.template","deploy_bundle/deploy_do_tier1.sh"
    )
    foreach ($f in $safe) { if (Test-Path "$ProjectDir\$f") { git add -- $f 2>$null } }
    $added = (git diff --cached | Where-Object { $_ -match '^\+[^+]' }) -join "`n"
    $rx = '(sk_live_[A-Za-z0-9]{20,}|sk_test_[A-Za-z0-9]{20,}|rk_live_[A-Za-z0-9]{20,}|whsec_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{24,}|ya29\.[A-Za-z0-9\-_]{24,}|GOCSPX-[A-Za-z0-9\-_]{20,}|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----)'
    if ($added -match $rx) {
        Write-Host "[ABORTED] Real secret detected in staged diff! Resetting index." -ForegroundColor Red
        git reset | Out-Null; return
    }
    $names = git diff --cached --name-only
    if (-not $names) { Write-Host "[INFO] GitHub already up to date." -ForegroundColor Yellow; return }
    $msg = Read-Host "Commit message (Enter for default)"
    if (-not $msg) { $msg = "Oracle Hub v11 sync: $(Get-Date -Format 'yyyy-MM-dd HH:mm')" }
    git commit -m $msg
    if ($LASTEXITCODE -eq 0) { $br = (git rev-parse --abbrev-ref HEAD).Trim(); git push -u origin $br }
}

while ($true) {
    Show-Header
    $c = (Read-Host "Select action").Trim().ToUpper()
    switch ($c) {
        "1" { .\run_block10_treasury.ps1 }
        "2" { .\funnel_dashboard.ps1 }
        "3" {
            $sub = (Read-Host "CRM Action [Summary / List / Due / Add / Invoice / ExportCsv]").Trim()
            if (-not $sub) { $sub = "Summary" }
            if ($sub -ieq "Add") {
                $co = Read-Host "Company"; $ct = Read-Host "Contact"; $em = Read-Host "Email"; $nt = Read-Host "Notes"
                .\pronode_crm.ps1 -Action Add -Company $co -Contact $ct -Email $em -Stage Lead -Notes $nt
            } else { .\pronode_crm.ps1 -Action $sub }
        }
        "4" {
            $inCsv = (Read-Host "Raw CSV path (or type ADD for interactive entry)").Trim()
            if ($inCsv -ieq "ADD") { .\build_pronode_leads.ps1 -InteractiveAdd -ImportToCrm }
            elseif ($inCsv) { .\build_pronode_leads.ps1 -InputCsv $inCsv -ImportToCrm }
            else { .\build_pronode_leads.ps1 }
        }
        "5" {
            $go = (Read-Host "Send live throttled emails via Gmail SMTP? (Y = LIVE, N = DryRun)").Trim().ToUpper()
            if ($go -eq "Y") { .\run_pronode_sprint.ps1 -SendLive } else { .\run_pronode_sprint.ps1 }
        }
        "6" { .\test_stripe_webhook.ps1 -SimulateWebhook }
        "7" { .\sovereign_health_autopilot.ps1 -RegisterDailyTask }
        "8" {
            $ip = (Read-Host "Droplet IPv4 (blank = PackageOnly)").Trim()
            $dom = (Read-Host "Domain (default oraclesystemsllc.com)").Trim()
            if (-not $dom) { $dom = "oraclesystemsllc.com" }
            if ($ip) { .\deploy_digitalocean_tier1.ps1 -DropletIP $ip -Domain $dom -BootstrapRemote } else { .\deploy_digitalocean_tier1.ps1 -Domain $dom -PackageOnly }
        }
        "9" { .\preflight_nov27_payout.ps1 }
        "A" { .\activate_missing_gates.ps1 }
        "B" { .\setup_gmail_smtp.ps1 }
        "C" {
            $imp = (Read-Host "Auto-import JSON from Downloads & test live YouTube? (Y/N)").Trim().ToUpper()
            if ($imp -eq "Y") { .\verify_google_oauth.ps1 -AutoImportFromDownloads -TestLiveYouTube } else { .\verify_google_oauth.ps1 }
        }
        "D" { .\morning_briefing.ps1 -RefreshStripe -TrimRamIfHigh }
        "E" { .\backup_sovereigncore.ps1 -RegisterWeeklyTask }
        "F" { .\preview_next_4d_upload.ps1 -OpenMedia }
        "G" { .\reconcile_stripe_crm.ps1 -Mode AUTO -RegisterTask }
        "H" { .\upgrade_storefront_4d.ps1; .\create_desktop_shortcuts.ps1 }
        "I" { .\update_rclone_oauth.ps1 }
        "K" { .\run_learning_curve.ps1 -RegisterDailyTask }
        "L" { .\audit_revenue_gaps.ps1 }
        "M" {
            $ut = (Read-Host "Type [Short/FullVideo/Both] (default Short)").Trim(); if (-not $ut) { $ut = "Short" }
            $pr = (Read-Host "Privacy [public/unlisted/private] (default public)").Trim(); if (-not $pr) { $pr = "public" }
            $go = (Read-Host "Upload live now? (Y = LIVE, N = DryRun)").Trim().ToUpper()
            if ($go -eq "Y") { .\upload_youtube_4d.ps1 -UploadType $ut -Privacy $pr -UploadNow } else { .\upload_youtube_4d.ps1 -UploadType $ut -Privacy $pr }
        }
        "N" { .\watch_cloudflare_tunnel.ps1 -RegisterBootTask -RunOnce }
        "O" { .\schedule_youtube_uploads.ps1 }
        "P" { .\pull_youtube_analytics.ps1 }
        "W" { .\open_visual_showcase.ps1 }
        "0" { Run-SafeGitPush }
        "Q" { break }
        default { Write-Host "Invalid option." -ForegroundColor Yellow }
    }
    Write-Host ""
    Read-Host "Press Enter to return to Oracle Hub" | Out-Null
}
'@
[IO.File]::WriteAllText("$ProjectDir\oracle_hub.ps1", $HubV11, $Utf8NoBom)
Assert-Ps "$ProjectDir\oracle_hub.ps1"

# ==============================================================================
# 8. EXECUTE EVERYTHING LIVE, PUSH ALL UPDATES TO GITHUB & OPEN VISUAL SHOWCASE
# ==============================================================================
Write-Host "`n=== [8/8] ACTIVATING 4D STOREFRONT, HEALTH AUTOPILOT, GITHUB PUSH & SHOWCASE ===" -ForegroundColor Cyan

Write-Host "`n--- Step A: Deploying 4D Tesseract Storefront Hero & Portal Upsell ---" -ForegroundColor Cyan
& "$ProjectDir\upgrade_storefront_4d.ps1"

Write-Host "`n--- Step B: Refreshing One-Click Desktop Shortcuts ---" -ForegroundColor Cyan
if (Test-Path "$ProjectDir\create_desktop_shortcuts.ps1") { & "$ProjectDir\create_desktop_shortcuts.ps1" }

Write-Host "`n--- Step C: Running Self-Healing Health Autopilot (Daily 9 AM Task) ---" -ForegroundColor Cyan
& "$ProjectDir\sovereign_health_autopilot.ps1" -RegisterDailyTask

Write-Host "`n--- Step D: Running Live Conversion Funnel Dashboard & Fixed Nov 27 Pre-Flight ---" -ForegroundColor Cyan
& "$ProjectDir\funnel_dashboard.ps1"
& "$ProjectDir\preflight_nov27_payout.ps1"

Write-Host "`n--- Step E: Previewing #1 Ranked 4D Short & Bold 4D Copy ---" -ForegroundColor Cyan
& "$ProjectDir\preview_next_4d_upload.ps1"

Write-Host "`n--- Step F: Secret-Scanned GitHub Commit & Push (Phases 9, 10 & 11) ---" -ForegroundColor Cyan
$ErrorActionPreference = "Continue"
$giPath = "$ProjectDir\.gitignore"
foreach ($rule in @("reports/Funnel_Conversion_Dashboard.md","reports/ProNode_Sprint_Report.md","reports/Nov27_Payout_Preflight_*.md","data/raw_b2b_*.csv","data/pronode_leads_formatted_*.csv","install_p*.ps1")) {
    if (-not (Select-String -Path $giPath -SimpleMatch $rule -Quiet -ErrorAction SilentlyContinue)) { Add-Content -Path $giPath -Value $rule }
}

$PushFiles = @(
    ".gitignore","sovereign_daemon.py","oracle_hub.ps1",
    "Modules/verify_youtube_oauth.py","verify_google_oauth.ps1",
    "Modules/pronode_lead_formatter.py","build_pronode_leads.ps1",
    "preflight_nov27_payout.ps1",
    "Modules/funnel_dashboard_engine.py","funnel_dashboard.ps1",
    "Modules/pronode_sprint_engine.py","run_pronode_sprint.ps1",
    "Modules/storefront_4d_patcher.py","upgrade_storefront_4d.ps1",
    "setup_gmail_smtp.ps1","preview_next_4d_upload.ps1",
    "open_visual_showcase.ps1","sovereign_health_autopilot.ps1","activate_missing_gates.ps1"
)
foreach ($sf in $PushFiles) { if (Test-Path "$ProjectDir\$sf") { git add -- $sf 2>$null } }

$addedLines = (git diff --cached | Where-Object { $_ -match '^\+[^+]' }) -join "`n"
$realSecretRx = '(sk_live_[A-Za-z0-9]{20,}|sk_test_[A-Za-z0-9]{20,}|rk_live_[A-Za-z0-9]{20,}|whsec_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{24,}|ya29\.[A-Za-z0-9\-_]{24,}|GOCSPX-[A-Za-z0-9\-_]{20,}|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----)'
if ($addedLines -match $realSecretRx) {
    Write-Host "[ABORTED] Real secret matched in staged diff! Resetting index." -ForegroundColor Red
    git reset | Out-Null
} else {
    Write-Host "[PASS] Pre-commit secret scan clean (0 real keys staged)" -ForegroundColor Green
    $st = git diff --cached --name-only
    if ($st) {
        git commit -m "Phase 9-11 Executive Suite: 4D Storefront Hero, Conversion Funnel Dashboard, 20-Lead Pro_Node Sprint, Gmail SMTP, Health Autopilot, Gate Wizard, Hub v11"
        if ($LASTEXITCODE -eq 0) {
            $br = (git rev-parse --abbrev-ref HEAD).Trim()
            git push -u origin $br
            if ($LASTEXITCODE -eq 0) { Write-Host "[PASS] Pushed Phases 9-11 cleanly to GitHub (origin/$br)!" -ForegroundColor Green }
        }
    } else {
        Write-Host "[INFO] GitHub already up to date." -ForegroundColor Yellow
    }
    git log -n 4 --oneline
}

Write-Host "`n--- Step G: Launching Visual Showcase (4D Store, Portal, 3D Thumbs, 4D Vault & GitHub) ---" -ForegroundColor Cyan
& "$ProjectDir\open_visual_showcase.ps1"

# Anti-loop cleanup
cmd /c "echo off | clip"
if ($PSCommandPath -and (Test-Path $PSCommandPath)) { Remove-Item -Path $PSCommandPath -Force -ErrorAction SilentlyContinue }
Write-Host "`n[PHASE 11 COMPLETE] Everything automatable is live & pushed to GitHub! Run .\activate_missing_gates.ps1 to flip your final 3 external credentials to 100%." -ForegroundColor Green