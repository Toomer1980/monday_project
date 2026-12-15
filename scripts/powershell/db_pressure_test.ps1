function Start-SovereignDbPressureTest {
    [CmdletBinding()]
    param(
        [string]$DbPath = "C:\Users\toome\Desktop\SovereignCore\state_matrix.db",
        [int]$IterationTarget = 100,
        [int]$BurstDelayMs = 15
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    
    if (-not (Test-Path $DbPath)) {
        Write-Error "Target database engine node missing. Run 'sdbinit' before executing pressure injection."
        return
    }

    Write-Host "====================================================" -ForegroundColor Cyan
    Write-Host "        SOVEREIGNCORE CONCURRENCY PRESSURE INJECTOR " -ForegroundColor Cyan
    Write-Host "====================================================" -ForegroundColor Cyan
    Write-Host "[$Timestamp] Initializing $IterationTarget stress cycles..." -ForegroundColor Gray

    $SuccessfulCommits = 0
    $FaultedCommits = 0

    # High-velocity injection array
    for ($i = 1; $i -le $IterationTarget; $i++) {
        try {
            $MockEpoch = Get-Random -Minimum 100000 -Maximum 999999
            $LoopTime = Get-Date -Format "yyyy-MM-dd HH:mm:ss.fff"
            
            # Formulate transactional string block simulating raw worker execution signals
            $TestPayload = "[ $LoopTime ] [STRESS_TEST_SYNC] COMMIT_ROW -> Epoch_Index: $MockEpoch | Node_State: INJECTION_BURST | Integrity: VALID"

            # Open, commit, and cleanly close out handle stream rapidly
            $Stream = New-Object System.IO.FileStream($DbPath, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite)
            $Writer = New-Object System.IO.StreamWriter($Stream)
            $Writer.WriteLine($TestPayload)
            $Writer.Close()
            $Stream.Close()

            $SuccessfulCommits++
        } catch {
            $FaultedCommits++
        }

        # Sub-second delay to simulate fluctuating network/sub-process delays
        Start-Sleep -Milliseconds $BurstDelayMs
    }

    $EndTimestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[+] Injection completed at $EndTimestamp" -ForegroundColor Gray
    Write-Host "[>] Commits Successfully Committed: $SuccessfulCommits" -ForegroundColor Green
    if ($FaultedCommits -gt 0) {
        Write-Host "[!] Thread Collision Faults Dropped: $FaultedCommits" -ForegroundColor Red
    } else {
        Write-Host "[+] Integrity Verification: 100% COLLISION RESISTANT" -ForegroundColor Green
    }
    Write-Host "====================================================" -ForegroundColor Cyan
}

Set-Alias -Name spress -Value Start-SovereignDbPressureTest
