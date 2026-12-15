$LogFile       = "C:\Users\toome\Desktop\SovereignCore\Logs\mempool_stream.log"
$DivinationLog = "C:\Users\toome\Desktop\SovereignCore\Logs\prophet_divination.log"
$UI_StateFile  = "C:\Users\toome\Desktop\SovereignCore\Logs\.prophet_state"

if (Test-Path $LogFile) {
    # Isolate the last 12 block cycles to measure localized market momentum
    $RecentData = Get-Content -Path $LogFile -Tail 12 | Select-String "Fastest: (\d+)" -AllMatches
    
    $Fees = @()
    foreach ($Match in $RecentData) {
        $Fees += [int]$Match.Matches.Groups[1].Value
    }

    if ($Fees.Count -ge 4) {
        $StartFee = $Fees[0]
        $EndFee   = $Fees[-1]
        $Delta    = $EndFee - $StartFee
        
        $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        
        # Entropy Divination: Calculate trajectory and time-to-strike
        if ($Delta -lt 0) {
            # Market is cooling. Calculate average drop per cycle.
            $Velocity = [math]::Abs($Delta) / $Fees.Count
            if ($Velocity -gt 0) {
                $BlocksToPhi = [math]::Round(($EndFee - 5) / $Velocity)
                if ($BlocksToPhi -lt 0) { $BlocksToPhi = 0 }
                
                $Divination = "[$Timestamp] [PROPHET] Entropy Trajectory: DESCENDING. Phi-Floor anticipated in ~$BlocksToPhi cycles."
                Write-Host $Divination -ForegroundColor Yellow
                $Divination | Out-File -FilePath $DivinationLog -Append
                
                # Export state for A.I.G.I.S. UI to read
                Set-Content -Path $UI_StateFile -Value "DESCENDING | ETA: ~$BlocksToPhi CYCLES"
            }
        } elseif ($Delta -gt 0) {
            $Divination = "[$Timestamp] [PROPHET] Entropy Trajectory: ASCENDING. Divination suspended."
            Set-Content -Path $UI_StateFile -Value "ASCENDING | WAITING FOR REVERSAL"
        } else {
            Set-Content -Path $UI_StateFile -Value "STAGNANT | ZERO VELOCITY"
        }
    }
}
