function Initialize-SovereignDB {
    $DBPath = "C:\Users\toome\Desktop\SovereignCore\state_matrix.db"
    if (!(Test-Path $DBPath)) {
        Write-Host "[*] Provisioning atomic SQLite state matrix..." -ForegroundColor Yellow
        try {
            New-Item -ItemType File -Path $DBPath -Force | Out-Null
            Write-Host "[+] Atomic state engine allocated." -ForegroundColor Green
        } catch { Write-Host "[-] Failed." -ForegroundColor Red }
    }
}

function Start-SovereignCore {
    $CorePath = "C:\Users\toome\Desktop\SovereignCore"
    Set-Location $CorePath
    if (Test-Path ".\orchestrator.ps1") {
        .\orchestrator.ps1
    } else {
        Write-Warning "Core orchestrator not found."
    }
}

function Start-SovereignHUD {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location 'C:\Users\toome\Desktop\SovereignCore'; & .\hud_client.ps1"
}

Set-Alias -Name score -Value Start-SovereignCore
Set-Alias -Name shud -Value Start-SovereignHUD

# SovereignCore CLI Task Dispatcher
function Send-SovereignTask {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory=$false, Position=0)]
        [string]$TaskName = "CLI-Task-$((Get-Date).ToString('yyyyMMdd-HHmmss'))",

        [Parameter(Mandatory=$false, Position=1)]
        [hashtable]$Payload = @{},

        [Parameter(Mandatory=$false)]
        [string]$Endpoint = "http://127.0.0.1:8000"
    )

    $tokenFile = "C:\Users\toome\Desktop\SovereignCore\config\api_key.token"
    if (-not (Test-Path $tokenFile)) {
        Write-Error "API token file not found at $tokenFile"
        return
    }

    $apiKey = (Get-Content $tokenFile).Trim()
    $headers = @{
        "X-API-Key"    = $apiKey
        "Content-Type" = "application/json"
    }

    $body = @{
        task_name = $TaskName
        payload   = $Payload
    } | ConvertTo-Json

    try {
        $response = Invoke-RestMethod -Uri "$Endpoint/api/task/submit" -Method POST -Headers $headers -Body $body
        Write-Host "[QUEUED] Task: $TaskName | Queue Depth: $($response.queue_depth)" -ForegroundColor Green
        return $response
    } catch {
        Write-Host "[!] Failed to dispatch task: $_" -ForegroundColor Red
    }
}


# SovereignCore Queue Purge Cmdlet
function Clear-SovereignQueue {
    $token = (Get-Content "C:\Users\toome\Desktop\SovereignCore\config\api_key.token").Trim()
    $res = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/tasks/purge" -Method POST -Headers @{ "X-API-Key" = $token }
    Write-Host "[PURGED] Drained $($res.purged_count) pending jobs." -ForegroundColor Yellow
}
Set-Alias -Name csq -Value Clear-SovereignQueue

# SovereignCore Audit Plugins Dispatcher
function Invoke-SovereignAudit {
    $token = (Get-Content "C:\Users\toome\Desktop\SovereignCore\config\api_key.token").Trim()
    $res = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/plugins/audit" -Method POST -Headers @{ "X-API-Key" = $token }
    Write-Host "[AUDITS QUEUED] Dispatched Disk, Log Rotation, and Network Latency plugins (IDs: $($res.queued_plugins -join ', '))" -ForegroundColor Green
}

# SovereignCore DPAPI Secret Setter
function Set-SovereignSecret {
    param([Parameter(Mandatory=$true)][string]$Key, [Parameter(Mandatory=$true)][string]$Value)
    & "C:\Users\toome\AppData\Local\Programs\Python\Python311\python.exe" "C:\Users\toome\Desktop\SovereignCore\modules\vault.py" set $Key $Value
}

# SovereignCore DPAPI Secret Getter
function Get-SovereignSecret {
    param([Parameter(Mandatory=$true)][string]$Key)
    & "C:\Users\toome\AppData\Local\Programs\Python\Python311\python.exe" "C:\Users\toome\Desktop\SovereignCore\modules\vault.py" get $Key
}
