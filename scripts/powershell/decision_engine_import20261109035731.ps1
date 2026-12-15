$LogFile = "C:\Users\toome\Desktop\SovereignCore\Logs\mempool_stream.log"
$DecisionLog = "C:\Users\toome\Desktop\SovereignCore\Logs\decision_matrix.log"

if (Test-Path $LogFile) {
    # Extract the latest streaming data line
    $LatestLine = Get-Content -Path $LogFile -Tail 1
    if ($LatestLine -match "Fastest: (\d+)") {
        $CurrentFee = [int]$Matches[1]
        $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        
        # Core Geometric Threshold Check (Target Floor Resonance)
        if ($CurrentFee -le 5) {
            $AlertString = "[$Timestamp] [RESONANCE MATCH] Fee of $CurrentFee sat/vB matches optimal Phi positioning floor (< 1.618 * 5). Executing drafting sequence..."
            Write-Output $AlertString
            $AlertString | Out-File -FilePath $DecisionLog -Append
        }
    }
}
