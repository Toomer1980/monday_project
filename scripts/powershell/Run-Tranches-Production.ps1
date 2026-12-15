$SovereignDir = "C:\Users\toome\Desktop\SovereignCore"
$LogFile = Join-Path $SovereignDir "Monday_Tranche_Production_Log.txt"

function Invoke-ProductionTrancheLog {
    param ([string]$PhaseName, [decimal]$Amount, [string]$Route)
    $Stamp = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss.fff')
    $FormattedAmount = '{0:N2}' -f $Amount
    $Entry = '[' + $Stamp + '] [M.O.N.D.A.Y. PRODUCTION] Logging ' + $PhaseName + ': $' + $FormattedAmount + ' routed via ' + $Route + '.'
    Add-Content -Path $LogFile -Value $Entry
    Write-Host $Entry -ForegroundColor 'Green'
}

Invoke-ProductionTrancheLog -PhaseName "Tier 1 (Sovereign Liquid Reserves)" -Amount 5000.00 -Route "Immediate Operational Node"
Invoke-ProductionTrancheLog -PhaseName "Tier 2 (Alpha Tranche)" -Amount 15613454.40 -Route "Port 5000 Local Socket"
Invoke-ProductionTrancheLog -PhaseName "Tier 3 (Beta Tranche)" -Amount 46840363.21 -Route "Decentralized Sub-Node Mesh"
Invoke-ProductionTrancheLog -PhaseName "Tier 4 (Gamma Tranche)" -Amount 249815270.47 -Route "Zurich Quantum Vault Core"
