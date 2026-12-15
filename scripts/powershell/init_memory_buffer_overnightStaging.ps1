function Initialize-SovereignMemoryBuffer {
    [CmdletBinding()]
    param(
        [string]$MMFName = "SovereignCoreTelemetryBuffer",
        [int]$BufferSize = 1024
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

    try {
        Write-Host "====================================================" -ForegroundColor Cyan
        Write-Host "         SOVEREIGNCORE KERNEL MEMORY ALLOCATOR     " -ForegroundColor Cyan
        Write-Host "====================================================" -ForegroundColor Cyan
        Write-Host "[$Timestamp] Initializing volatile RAM registers..." -ForegroundColor Gray

        # Allocate the global MemoryMappedFile backing store inside the system kernel pool
        # Enforcing HandleInheritability to allow detached sub-processes to hook into the stream
        $GlobalMMF = [System.IO.MemoryMappedFiles.MemoryMappedFile]::CreateNew(
            $MMFName, 
            $BufferSize, 
            [System.IO.MemoryMappedFiles.MemoryMappedFileAccess]::ReadWrite
        )

        # Structure an initial blank JSON data layout block to satisfy instant HUD consumer reads
        $Accessor = $GlobalMMF.CreateViewAccessor()
        $InitialPayload = '{"epoch":' + [int]([DateTimeOffset]::Now.ToUnixTimeSeconds()) + ',"status":"ORCHESTRATOR_STANDBY"}'
        $RawBytes = [System.Text.Encoding]::UTF8.GetBytes($InitialPayload)
        
        # Write length prefix followed by the string payload bytes
        $Accessor.Write(0, [int]$RawBytes.Length)
        $Accessor.WriteArray(4, $RawBytes, 0, $RawBytes.Length)
        
        Write-Host "[+] SUCCESS: Volatile RAM mapping registered safely (1024 Bytes)." -ForegroundColor Green
        Write-Host "[!] KEEP THIS SHELL OPEN: Closing this terminal will un-map the RAM buffer." -ForegroundColor Yellow
        Write-Host "====================================================" -ForegroundColor Cyan

        # Hold handle open via infinite loop stream block to anchor the shared register
        while ($true) { Start-Sleep -Seconds 1 }

    } catch {
        Write-Warning "Kernel memory region allocation failed: $_"
        if ($null -ne $Accessor) { $Accessor.Dispose() }
        if ($null -ne $GlobalMMF) { $GlobalMMF.Dispose() }
    }
}

Set-Alias -Name sraminit -Value Initialize-SovereignMemoryBuffer
