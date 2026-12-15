function Get-SovereignMemoryDiagnostics {
    [CmdletBinding()]
    param(
        [string]$MMFName = "SovereignCoreTelemetryBuffer",
        [string]$LogPath = "C:\Users\toome\Desktop\SovereignCore\diagnostics_health.log"
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    
    try {
        # Check active process thread footprints matching the core landscape
        $OrchestratorProc = Get-Process -Name powershell -ErrorAction SilentlyContinue | 
            Where-Object { $_.MainWindowTitle -match "orchestrator.ps1" -or $_.CommandLine -match "orchestrator.ps1" }
        
        $WorkingSetPrivate = if ($OrchestratorProc) { [Math]::Round(($OrchestratorProc.PrivateMemorySize64 / 1MB), 2) } else { 0 }
        $WorkingSetVirtual = if ($OrchestratorProc) { [Math]::Round(($OrchestratorProc.VirtualMemorySize64 / 1MB), 2) } else { 0 }

        # Verify kernel table object tracking link availability
        $MmfExists = $false
        try {
            $TestMMF = [System.IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($MMFName)
            $MmfExists = $true
            $TestMMF.Dispose()
        } catch {
            $MmfExists = $false
        }

        $MmfStatus = if ($MmfExists) { "ALLOCATED_ACTIVE" } else { "STALE_OR_MISSING" }

        # Construct analytical structural data frame
        $DiagPayload = "[ $Timestamp ] [DIAG] MMF: $MmfStatus | Private_WS: $WorkingSetPrivate MB | Virtual_WS: $WorkingSetVirtual MB"

        # Safe append directly to disk ledger
        $Stream = New-Object System.IO.FileStream($LogPath, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite)
        $Writer = New-Object System.IO.StreamWriter($Stream)
        $Writer.WriteLine($DiagPayload)
        $Writer.Close()
        $Stream.Close()

        Write-Host " [DIAGNOSTIC] Allocation snapshot recorded cleanly." -ForegroundColor Cyan
    } catch {
        Write-Warning "Diagnostic collection faulted: $_"
    }
}

Set-Alias -Name sdiag -Value Get-SovereignMemoryDiagnostics
