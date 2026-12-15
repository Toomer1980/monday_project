$OutboundDir = "C:\Users\toome\Desktop\SovereignCore\Outbound_Sign"
$AssetDir    = "C:\Users\toome\Desktop\SovereignCore\Strategic_Assets\Archipelago_Tracking"
$LegalDir    = "C:\Users\toome\Desktop\SovereignCore\Legal_Escrow"
$LogPath     = "C:\Users\toome\Desktop\SovereignCore\Logs\escrow_engine.log"

if (-not (Test-Path $LegalDir)) { New-Item -ItemType Directory -Path $LegalDir -Force | Out-Null }

$MatrixPath = "$AssetDir\asset_matrix.json"

if ((Test-Path $OutboundDir) -and (Test-Path $MatrixPath)) {
    $PendingPayloads = Get-ChildItem -Path $OutboundDir -Filter "*.txt"
    $AssetData = Get-Content $MatrixPath | ConvertFrom-Json
    $TopAsset = $AssetData[0].AssetName

    foreach ($Payload in $PendingPayloads) {
        $Timestamp = $Payload.BaseName -replace "PAYLOAD_", ""
        $LOI_Path = "$LegalDir\LOI_$Timestamp.docx" # Generated as text/rtf initially for compatibility

        if (-not (Test-Path $LOI_Path)) {
            $LOI_Content = @"
=========================================================
ORACLE SYSTEMS LLC - LETTER OF INTENT (LOI)
=========================================================
DATE: $(Get-Date -Format "yyyy-MM-dd")
ENTITY: Oracle Systems LLC
TARGET ASSET: $TopAsset

To Whom It May Concern,

This document serves as a formal Letter of Intent from Oracle Systems LLC regarding the preliminary acquisition phases of the physical asset designated as $TopAsset. 

Capital reserves are currently cryptographically secured and undergoing final signature protocols (REF: HASH-TARGET-$Timestamp). We require immediate commencement of escrow frameworks and sovereign transfer protocols.

Authorized by:
SovereignCore Automation // Escrow Divination Engine
=========================================================
"@
            
            Set-Content -Path $LOI_Path -Value $LOI_Content
            
            $LogMessage = "[$(Get-Date -Format 'HH:mm:ss')] [ESCROW] LOI generated for $TopAsset based on Payload $Timestamp."
            Write-Host "[??] $LogMessage" -ForegroundColor Magenta
            $LogMessage | Out-File -FilePath $LogPath -Append
        }
    }
}
