$root = "C:\Users\toome\OneDrive\Desktop\SovereignCore"
$bad = "C:\Users\toome\Desktop\SovereignCore"
$pyw = "C:\Users\toome\AppData\Local\Programs\Python\Python311\pythonw.exe"
$fixed = 0
$denied = 0
foreach ($t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue)) {
    if ([string]$t.State -eq "Disabled") { continue }
    $changed = $false
    $acts = @()
    foreach ($a in $t.Actions) {
        $exe = [string]$a.Execute
        $arg = [string]$a.Arguments
        $wd  = [string]$a.WorkingDirectory
        if ($exe -match '^(python|python\.exe|pythonw|pythonw\.exe)$') { $exe = $pyw; $changed = $true }
        if ($exe -and $exe.Contains($bad)) { $exe = $exe.Replace($bad, $root); $changed = $true }
        if ($arg -and $arg.Contains($bad)) { $arg = $arg.Replace($bad, $root); $changed = $true }
        if (-not $wd -or $wd.Contains($bad)) { $wd = $root; $changed = $true }
        $p = @{ Execute = $exe; WorkingDirectory = $wd }
        if ($arg) { $p["Argument"] = $arg }
        $acts += New-ScheduledTaskAction @p
    }
    if ($changed) {
        try {
            Set-ScheduledTask -TaskName $t.TaskName -Action $acts -ErrorAction Stop | Out-Null
            $fixed++
        } catch {
            $denied++
        }
    }
}
$out = @()
foreach ($t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue | Sort-Object TaskName)) {
    $info = Get-ScheduledTaskInfo -TaskName $t.TaskName -ErrorAction SilentlyContinue
    $a = $t.Actions | Select-Object -First 1
    $out += [PSCustomObject]@{
        Task = $t.TaskName
        State = [string]$t.State
        LastCode = if ($info) { $info.LastTaskResult } else { -1 }
        Execute = if ($a) { [string]$a.Execute } else { "" }
        Arguments = if ($a) { [string]$a.Arguments } else { "" }
        WorkDir = if ($a) { [string]$a.WorkingDirectory } else { "" }
    }
}
$out | ConvertTo-Json -Depth 4 | Set-Content -Path "C:\Users\toome\OneDrive\Desktop\SovereignCore\reports\scheduled_tasks_snapshot.json" -Encoding UTF8
Write-Host ("TASK_REPAIR_RESULT:" + $fixed + ":" + $denied)
