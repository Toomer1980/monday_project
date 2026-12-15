function Send-SovereignAlertAsync {
    [CmdletBinding()]
    param(
        [string]$Message,
        [string]$Uri = "http://127.0.0.1:9999/sovereign-alerts" # Target monitoring gateway endpoint
    )

    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $Payload = @{
        timestamp = $Timestamp
        origin    = "SovereignCore_Watchdog"
        alert     = $Message
    } | ConvertTo-Json -Compress

    # Package text array to raw payload bytes
    $Bytes = [System.Text.Encoding]::UTF8.GetBytes($Payload)

    # Initialize detached runspace background worker block to isolate web latency from core loop
    $ScriptBlock = {
        param($TargetUri, $DataBytes)
        try {
            $Client = New-Object System.Net.WebClient
            $Client.Headers.Add("Content-Type", "application/json")
            # Fire out outbound POST payload purely asynchronously
            $Client.UploadDataAsync((New-Object System.Uri($TargetUri)), "POST", $DataBytes)
        } catch {
            # Suppress network exceptions to prevent core runtime instability
        }
    }

    # Dispatch to background process pipeline
    $Runspace = [runspacefactory]::CreateRunspace()
    $Runspace.Open()
    $PowerShellInstance = [PowerShell]::Create().AddScript($ScriptBlock).AddArgument($Uri).AddArgument($Bytes)
    $PowerShellInstance.Runspace = $Runspace
    
    # Fire and forget; the worker handles its own execution track
    $null = $PowerShellInstance.BeginInvoke()
}

Set-Alias -Name salert -Value Send-SovereignAlertAsync
