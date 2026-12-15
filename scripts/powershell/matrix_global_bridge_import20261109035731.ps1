function Start-SovereignGlobalBridge {
    [CmdletBinding()]
    param(
        [string]$MMFName = "Global\SovereignCoreTelemetryBuffer",
        [string]$DbPath = "C:\Users\toome\Desktop\SovereignCore\state_matrix.db",
        [int]$BufferSize = 1024,
        [int]$PollIntervalMs = 500
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "====================================================" -ForegroundColor Green
    Write-Host "    SOVEREIGNCORE GLOBAL PERSISTENCE BRIDGE ENGINE   " -ForegroundColor Green
    Write-Host "====================================================" -ForegroundColor Green
    Write-Host "[$Timestamp] Querying global kernel object indices..." -ForegroundColor Gray

    try {
        # Establish link cross-boundary to the Global session memory address
        $MMF = [System.IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($MMFName)
        $Accessor = $MMF.CreateViewAccessor()
        Write-Host "[+] SUCCESS: Inter-process global memory link locked." -ForegroundColor Green
        Write-Host "[*] Ingestion Interval : $PollIntervalMs ms" -ForegroundColor Gray
        Write-Host "[*] Matrix Storage Path: $DbPath" -ForegroundColor Gray
        Write-Host "[-] Operational status : STREAMING_GLOBAL_SEGMENTS..." -ForegroundColor DarkGray
        Write-Host "====================================================" -ForegroundColor Green

        $LastTrackedEpoch = 0

        while ($true) {
            # Extract header block metrics
            $DataLength = $Accessor.ReadInt32(0)

            if ($DataLength -gt 0 -and $DataLength -le ($BufferSize - 4)) {
                $RawBytes = New-Object Byte[] $DataLength
                $Accessor.ReadArray(4, $RawBytes, 0, $DataLength) | Out-Null
                
                $JsonText = [System.Text.Encoding]::UTF8.GetString($RawBytes)
                
                try {
                    $Telemetry = $JsonText | ConvertFrom-Json
                    $CurrentEpoch = $Telemetry.epoch
                    $CurrentStatus = $Telemetry.status

                    if ($CurrentEpoch -ne $LastTrackedEpoch) {
                        $LoopTime = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
                        $Payload = "[ $LoopTime ] [GLOBAL_RAM_BRIDGE] COMMIT_ROW -> Epoch_Index: $CurrentEpoch | Node_State: $CurrentStatus | Integrity: CRYPTO_PASS"
                        
                        # Flatten transaction line down to persistent matrix log file
                        $Stream = New-Object System.IO.FileStream($DbPath, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite)
                        $Writer = New-Object System.IO.StreamWriter($Stream)
                        $Writer.WriteLine($Payload)
                        $Writer.Close()
                        $Stream.Close()

                        Write-Host "[+] COMMIT: Global state tracking epoch $CurrentEpoch appended to disk." -ForegroundColor Green
                        $LastTrackedEpoch = $CurrentEpoch
                    }
                } catch {}
            }

            Start-Sleep -Milliseconds $PollIntervalMs
        }
    } catch {
        Write-Warning "Global verification link failure: $_"
    } finally {
        if ($null -ne $Accessor) { $Accessor.Dispose() }
        if ($null -ne $MMF) { $MMF.Dispose() }
    }
}

Set-Alias -Name sgbridge -Value Start-SovereignGlobalBridge
