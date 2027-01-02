function Write-MondayLog {
    param([string]$Message, [string]$ProjectRoot)
    $TargetLogDir = "$ProjectRoot\Logs"
    if (-not (Test-Path $TargetLogDir)) { New-Item -ItemType Directory -Force -Path $TargetLogDir | Out-Null }
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path "$TargetLogDir\Monday.log" -Value "[$Timestamp] $Message"
}
