function Initialize-SovereignGlobalBuffer {
    [CmdletBinding()]
    param(
        [string]$MMFName = "Global\SovereignCoreTelemetryBuffer",
        [int]$BufferSize = 1024
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

    try {
        Write-Host "====================================================" -ForegroundColor Cyan
        Write-Host "     SOVEREIGNCORE GLOBAL KERNEL MEMORY ANCHOR      " -ForegroundColor Cyan
        Write-Host "====================================================" -ForegroundColor Cyan
        Write-Host "[$Timestamp] Instantiating global shared IPC layer..." -ForegroundColor Gray

        # Allocate via an explicit Global handle namespace to pierce process boundaries
        $GlobalMMF = [System.IO.MemoryMappedFiles.MemoryMappedFile]::CreateNew(
            $MMFName, 
            $BufferSize, 
            [System.IO.MemoryMappedFiles.MemoryMappedFileAccess]::ReadWrite
        )

        $Accessor = $GlobalMMF.CreateViewAccessor()
        $InitialPayload = '{"epoch":' + [int]([DateTimeOffset]::Now.ToUnixTimeSeconds()) + ',"status":"GLOBAL_STANDBY"}'
        $RawBytes = [System.Text.Encoding]::UTF8.GetBytes($InitialPayload)
        
        $Accessor.Write(0, [int]$RawBytes.Length)
        $Accessor.WriteArray(4, $RawBytes, 0, $RawBytes.Length)
        
        Write-Host "[+] SUCCESS: Global RAM mapping registered safely (1024 Bytes)." -ForegroundColor Green
        Write-Host "[!] Namespace Location: $MMFName" -ForegroundColor Yellow
        Write-Host "====================================================" -ForegroundColor Cyan

        while ($true) { Start-Sleep -Seconds 1 }

    } catch {
        Write-Warning "Global kernel region initialization failed: $_"
        if ($null -ne $Accessor) { $Accessor.Dispose() }
        if ($null -ne $GlobalMMF) { $GlobalMMF.Dispose() }
    }
}

Set-Alias -Name sginit -Value Initialize-SovereignGlobalBuffer
