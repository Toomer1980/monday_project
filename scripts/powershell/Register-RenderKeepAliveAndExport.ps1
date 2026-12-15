$act = New-ScheduledTaskAction -Execute "C:\Users\toome\AppData\Local\Programs\Python\Python311\pythonw.exe" -Argument '"C:\Users\toome\OneDrive\Desktop\SovereignCore\modules\render_keepalive_ping.py"' -WorkingDirectory "C:\Users\toome\OneDrive\Desktop\SovereignCore"
$trg = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 10)
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 2) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "SovereignCore_RenderKeepAlive_10Min" -Action $act -Trigger $trg -Settings $set -Force | Out-Null
$out = @()
foreach ($t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue | Sort-Object TaskName)) {
    $i = Get-ScheduledTaskInfo -TaskName $t.TaskName -ErrorAction SilentlyContinue
    $a = $t.Actions | Select-Object -First 1
    $out += [PSCustomObject]@{
        Task = $t.TaskName
        State = [string]$t.State
        LastCode = if ($i) { $i.LastTaskResult } else { -1 }
        Execute = if ($a) { [string]$a.Execute } else { "" }
        Arguments = if ($a) { [string]$a.Arguments } else { "" }
        WorkDir = if ($a) { [string]$a.WorkingDirectory } else { "" }
    }
}
$out | ConvertTo-Json -Depth 4 | Set-Content -Path "C:\Users\toome\OneDrive\Desktop\SovereignCore\reports\preflight_tasks_snapshot.json" -Encoding UTF8
