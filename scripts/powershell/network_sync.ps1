function Update-SovereignNetworkState {
    [CmdletBinding()]
    param(
        [string]$Path = "C:\Users\toome\Desktop\SovereignCore\state_matrix.db"
    )

    # Public unauthenticated REST endpoint definitions
    $BtcApi = "https://blockstream.info/api/blocks/tip/height"
    $FeeApi = "https://blockstream.info/api/fee-estimates"

    try {
        # Initialize native async web connection clients
        $WebClient = New-Object System.Net.WebClient
        
        # Pull high-speed current parameters
        $BlockHeight = $WebClient.DownloadString($BtcApi).Trim()
        $FeesRaw     = $WebClient.DownloadString($FeeApi).Trim()
        
        # Flatten raw data stream vectors
        $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        $StatePayload = "[ $Timestamp ] NET_SYNC -> Block: $BlockHeight | Fees: $FeesRaw"

        # Safe binary handle append to structural local storage
        if (Test-Path $Path) {
            $Stream = New-Object System.IO.FileStream($Path, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite)
            $Writer = New-Object System.IO.StreamWriter($Stream)
            $Writer.WriteLine($StatePayload)
            $Writer.Close()
            $Stream.Close()
            
            Write-Host " [NET_PRIMITIVE] Network metrics mirrored safely to matrix storage." -ForegroundColor Yellow
        }
    } catch {
        # Silent recovery vectors for transient connection drops
        Write-Warning "Network vector sync dropped: $_"
    }
}

Set-Alias -Name nsync -Value Update-SovereignNetworkState
