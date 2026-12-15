# 1. AUTONOMOUS LOG MAINTENANCE
$LogFile = "C:\Users\toome\Desktop\SovereignCore\Logs\mempool_stream.log"
if (Test-Path $LogFile) {
    $LogSize = (Get-Item $LogFile).Length
    if ($LogSize -gt 500000) { # Trigger truncation at ~500KB
        $Tail = Get-Content -Path $LogFile -Tail 100
        $Tail | Set-Content -Path $LogFile
        Write-Host "[*] [MAINTENANCE] Log file truncated to prevent disk bloat." -ForegroundColor DarkGray
    }
}

# 2. ORACLE SYSTEMS AUDIO ALERT ENGINE
$DraftDir  = "C:\Users\toome\Desktop\SovereignCore\Drafts"
$StateFile = "C:\Users\toome\Desktop\SovereignCore\Logs\.last_voice_alert"

if (Test-Path $DraftDir) {
    # Scan for the most recently generated transaction manifest
    $LatestDraft = Get-ChildItem -Path $DraftDir -Filter "*.json" | Sort-Object CreationTime -Descending | Select-Object -First 1
    
    if ($LatestDraft) {
        $LastAlert = ""
        if (Test-Path $StateFile) { $LastAlert = Get-Content -Path $StateFile }
        
        # If the latest draft hasn't been announced yet, trigger the .NET Speech API
        if ($LatestDraft.Name -ne $LastAlert) {
            Add-Type -AssemblyName System.Speech
            $Synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
            $Synth.Rate = 0 # Normal pacing
            
            # Formatted string for text-to-speech engine
            $Announcement = "Oracle Systems alert. Optimal Phi resonance achieved. Transaction drafted and awaiting signature."
            $Synth.Speak($Announcement)
            
            # Record the state so it only speaks once per draft
            Set-Content -Path $StateFile -Value $LatestDraft.Name
            Write-Host "[??] Audio alert dispatched via local synthesis." -ForegroundColor Cyan
        }
    }
}
