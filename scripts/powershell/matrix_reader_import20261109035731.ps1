function Get-SovereignMatrixLog {
    [CmdletBinding()]
    param(
        [string]$Path = "C:\Users\toome\Desktop\SovereignCore\state_matrix.db",
        [int]$TailBytes = 512
    )

    if (!(Test-Path $Path)) {
        Write-Warning "Target database storage matrix missing."
        return
    }

    try {
        # Open raw file streams bypass lock handles using FileShare flags
        $Stream = New-Object System.IO.FileStream($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        
        if ($Stream.Length -gt $TailBytes) {
            $Stream.Seek(-$TailBytes, [System.IO.SeekOrigin]::End) | Out-Null
        }

        $Reader = New-Object System.IO.BinaryReader($Stream)
        $Bytes = $Reader.ReadBytes($TailBytes)

        $Reader.Close()
        $Stream.Close()

        # Isolate the pure ASCII print range from the binary matrix chunks
        $CleanText = ""
        foreach ($Byte in $Bytes) {
            if ($Byte -ge 32 -and $Byte -le 126) {
                $CleanText += [char]$Byte
            } elseif ($Byte -eq 10 -or $Byte -eq 13) {
                $CleanText += [char]$Byte
            }
        }

        # Parse segmented strings out cleanly
        $Lines = $CleanText -split "`r`n" | Where-Object { $_ -match "Synchronization Complete" }
        foreach ($Line in $Lines) {
            if ($Line.Trim()) {
                Write-Host " [HEX_CORE_EXTRACT] $($Line.Trim())" -ForegroundColor Magenta
            }
        }
    } catch {
        Write-Warning "Hex sector isolation exception: $_"
    }
}

# Bind shorthand system reference
Set-Alias -Name slog -Value Get-SovereignMatrixLog
