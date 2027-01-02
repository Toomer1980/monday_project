$logPath = "$HOME\Desktop\HUD_Telemetry.csv"
Write-Host "Initializing Enhanced PowerShell Terminal HUD -> $logPath" -ForegroundColor Cyan

if (-not (Test-Path $logPath)) {
    [System.IO.File]::WriteAllText($logPath, "Timestamp,CPU_Pct,RAM_Pct,Mempool_Fee_Sat,Alert_Flag`n", [System.Text.Encoding]::UTF8)
}

$counter = 0
try {
    while ($true) {
        $counter++
        $timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        
        $os = Get-CimInstance Win32_OperatingSystem
        $totalMem = $os.TotalVisibleMemorySize
        $freeMem = $os.FreePhysicalMemory
        $ramPct = [math]::Round((($totalMem - $freeMem) / $totalMem) * 100, 2)
        
        $processors = Get-CimInstance Win32_Processor
        $cpuTotal = 0
        $cpuCount = 0
        foreach ($p in $processors) {
            $cpuTotal += $p.LoadPercentage
            $cpuCount++
        }
        $cpu = if ($cpuCount -gt 0) { [math]::Round($cpuTotal / $cpuCount, 2) } else { 0 }

        $fee = 0
        try {
            $response = Invoke-RestMethod -Uri "https://mempool.space/api/v1/fees/recommended" -TimeoutSec 2 -ErrorAction Stop
            $fee = $response.fastestFee
        } catch {
            $fee = "N/A"
        }

        $alertFlag = "NORMAL"
        if ($fee -ne "N/A" -and [int]$fee -gt 50) {
            $alertFlag = "HIGH_FEE_ALERT"
        }
        if ($ramPct -gt 90) {
            $alertFlag = "HIGH_RAM_ALERT"
        }

        [System.IO.File]::AppendAllText($logPath, "$timestamp,$cpu,$ramPct,$fee,$alertFlag`n", [System.Text.Encoding]::UTF8)

        $statusMsg = "Last Log: $timestamp [CPU: $cpu\% \vert{} RAM:$ramPct% | Fee: $fee sat/vB \vert{} Status:$alertFlag]"
        if ($alertFlag -ne "NORMAL") {
            [Console]::ForegroundColor = [System.ConsoleColor]::Yellow
        }
        [Console]::Write("`r[HUD] Ticks: $counter - $statusMsg     ")
        [Console]::ResetColor()

        Start-Sleep -Seconds 5
    }
}
finally {
    Write-Host "`n[!] Terminal HUD terminated cleanly." -ForegroundColor Yellow
}