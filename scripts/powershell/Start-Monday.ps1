$ProjectDir = "$HOME\MONDAY_Master_Engine"
$CoreDir = "$ProjectDir\Core"

if (Test-Path "$CoreDir\Logging.ps1") {
    . "$CoreDir\Logging.ps1"
}
if (Test-Path "$CoreDir\MempoolMonitor.ps1") {
    . "$CoreDir\MempoolMonitor.ps1"
}

Add-Type -AssemblyName System.Speech

$global:TTS = New-Object System.Speech.Synthesis.SpeechSynthesizer
$global:TTS.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male)
$global:TTS.Rate = 1

function Speak-Monday ([string]$Text) {
    Write-Host "`n[M.O.N.D.A.Y.]: $Text" -ForegroundColor Cyan
    if (Get-Command Write-MondayLog -ErrorAction SilentlyContinue) {
        Write-MondayLog "TTS: $Text" $ProjectDir
    }
    $global:TTS.SpeakAsyncCancelAll()
    $global:TTS.SpeakAsync($Text) | Out-Null
}

$GrammarBuilder = New-Object System.Speech.Recognition.GrammarBuilder
$Choices = New-Object System.Speech.Recognition.Choices
$Choices.Add(@(
    "hello monday",
    "system diagnostic",
    "check memory",
    "list top tasks",
    "check network",
    "bitcoin fees",
    "who am i",
    "open development folder",
    "clear console",
    "shutdown engine"
))
$GrammarBuilder.Append($Choices)
$Grammar = New-Object System.Speech.Recognition.Grammar($GrammarBuilder)

$global:STT = New-Object System.Speech.Recognition.SpeechRecognitionEngine
$global:STT.SetInputToDefaultAudioDevice()
$global:STT.LoadGrammar($Grammar)

$Action = {
    param($Sender, $Event)
    $Confidence = $Event.Result.Confidence
    $Text = $Event.Result.Text
    if ($Confidence -lt 0.60) { return }

    Write-Host "`n[Input]: '$Text' ($([math]::Round($Confidence * 100))%)" -ForegroundColor Yellow
    if (Get-Command Write-MondayLog -ErrorAction SilentlyContinue) {
        Write-MondayLog "Recognized: $Text (Confidence: $Confidence)" $ProjectDir
    }

    switch ($Text) {
        "hello monday" { 
            Speak-Monday "At your service, Thomas. Core systems nominal." 
        }
        "system diagnostic" {
            $CPU = (Get-CimInstance Win32_Processor).LoadPercentage
            Speak-Monday "Processor load is at $CPU percent."
        }
        "check memory" {
            $RAM = Get-CimInstance Win32_OperatingSystem
            $FreeGB = [math]::Round($RAM.FreePhysicalMemory / 1MB, 2)
            Speak-Monday "$FreeGB gigabytes of physical memory available."
        }
        "list top tasks" {
            $Top = (Get-Process | Sort-Object CPU -Descending | Select-Object -First 2 -ExpandProperty ProcessName) -join ", "
            Speak-Monday "Primary consumers are $Top."
        }
        "check network" {
            if (Get-Command Get-LocalNetworkIP -ErrorAction SilentlyContinue) {
                Speak-Monday (Get-LocalNetworkIP)
            } else {
                Speak-Monday "Network module unavailable."
            }
        }
        "bitcoin fees" {
            if (Get-Command Get-BitcoinNetworkStatus -ErrorAction SilentlyContinue) {
                Speak-Monday (Get-BitcoinNetworkStatus)
            } else {
                Speak-Monday "Blockchain telemetry module unavailable."
            }
        }
        "who am i" { 
            Speak-Monday "You are Thomas, primary operator." 
        }
        "open development folder" {
            Start-Process explorer.exe "$ProjectDir"
            Speak-Monday "Opening workspace directory."
        }
        "clear console" {
            Clear-Host
            Speak-Monday "Console cleared."
        }
        "shutdown engine" {
            Speak-Monday "Shutting down engine. Goodbye."
            Start-Sleep -Seconds 2
            $global:STT.RecognizeAsyncStop()
            $global:STT.Dispose()
            $global:TTS.Dispose()
            Exit
        }
    }
}

Register-ObjectEvent -InputObject $global:STT -EventName "SpeechRecognized" -Action $Action | Out-Null
$global:STT.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Multiple)

Clear-Host
Write-Host "M.O.N.D.A.Y. Full Unified Engine Online" -ForegroundColor Green
Speak-Monday "M.O.N.D.A.Y. logging and telemetry subsystems fully active."

while ($true) { Start-Sleep -Milliseconds 250 }
