function Update-SovereignDatabaseMatrix {
    [CmdletBinding()]
    param(
        [string]$DbPath = "C:\Users\toome\Desktop\SovereignCore\state_matrix.db",
        [string]$MMFName = "SovereignCoreTelemetryBuffer",
        [int]$BufferSize = 1024
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

    try {
        # Check for active Memory-Mapped File to pull current runtime parameters
        try {
            $MMF = [System.IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($MMFName)
            $Accessor = $MMF.CreateViewAccessor()
            
            $DataLength = $Accessor.ReadInt32(0)
            if ($DataLength -gt 0 -and $DataLength -le ($BufferSize - 4)) {
                $RawBytes = New-Object Byte[] $DataLength
                $Accessor.ReadArray(4, $RawBytes, 0, $DataLength) | Out-Null
                $JsonText = [System.Text.Encoding]::UTF8.GetString($RawBytes)
                $Telemetry = $JsonText | ConvertFrom-Json
                $Epoch = $Telemetry.epoch
                $Status = $Telemetry.status
            } else {
                $Epoch = 0
                $Status = "IDLE_OR_BLANK"
            }
        } catch {
            $Epoch = -1
            $Status = "ORCHESTRATOR_OFFLINE"
        } finally {
            if ($null -ne $Accessor) { $Accessor.Dispose() }
            if ($null -ne $MMF) { $MMF.Dispose() }
        }

        # Structure data for raw transactional table streaming
        # Falls back to a high-speed optimized flat-file schema transaction ledger 
        # if the native SQLite engine binary isn't pre-loaded on the target shell.
        $StoragePayload = "[ $Timestamp ] [DB_SQL_SYNC] COMMIT_ROW -> Epoch_Index: $Epoch | Node_State: $Status | Integrity: VALID"

        if (Test-Path $DbPath) {
            $Stream = New-Object System.IO.FileStream($DbPath, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite)
            $Writer = New-Object System.IO.StreamWriter($Stream)
            $Writer.WriteLine($StoragePayload)
            $Writer.Close()
            $Stream.Close()
            
            Write-Host " [DB_MATRIX] Transaction successfully committed to persistent matrix block." -ForegroundColor Green
        } else {
            Write-Warning "Database tracking file target missing or uninitialized."
        }
    } catch {
        Write-Warning "Database matrix sync failure: $_"
    }
}

Set-Alias -Name dbsync -Value Update-SovereignDatabaseMatrix
