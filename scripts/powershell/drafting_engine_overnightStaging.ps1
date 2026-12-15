$DecisionLog = "C:\Users\toome\Desktop\SovereignCore\Logs\decision_matrix.log"
$DraftDir    = "C:\Users\toome\Desktop\SovereignCore\Drafts"
$StateFile   = "C:\Users\toome\Desktop\SovereignCore\Logs\.last_alerted_fee"

if (-not (Test-Path $DraftDir)) { New-Item -ItemType Directory -Path $DraftDir -Force | Out-Null }

if (Test-Path $DecisionLog) {
    $LatestMatch = Get-Content -Path $DecisionLog -Tail 1
    if ($LatestMatch -match "Fee of (\d+) sat/vB") {
        $TargetFee = $Matches[1]
        
        $LastFee = ""
        if (Test-Path $StateFile) { $LastFee = Get-Content -Path $StateFile }
        
        # State Check: Only fire if this is a fresh fee change
        if ($TargetFee -ne $LastFee) {
            $Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
            $DraftPath = "$DraftDir\TX_DRAFT_$Timestamp.json"
            
            # Structuring the target data profile
            $DraftPayload = @{
                timestamp          = (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
                targetFeeSatVb     = [int]$TargetFee
                allocationStrategy = "Phi-Floor-Accumulate"
                status             = "QUEUED_FOR_SIGNING"
            } | ConvertTo-Json
            
            # Commit files directly to local workspace
            Set-Content -Path $DraftPath -Value $DraftPayload
            Set-Content -Path $StateFile -Value $TargetFee
            
            Write-Host "[??] [JARVIS ENGINE] Fresh fee state locked ($TargetFee sat/vB). Transaction manifest written to \Drafts\" -ForegroundColor Magenta
        }
    }
}
