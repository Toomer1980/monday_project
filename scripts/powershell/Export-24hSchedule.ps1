$out = @()
foreach ($t in (Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue)) {
    if ([string]$t.State -eq "Disabled") { continue }
    $i = Get-ScheduledTaskInfo -TaskName $t.TaskName -ErrorAction SilentlyContinue
    $a = $t.Actions | Select-Object -First 1
    $out += [PSCustomObject]@{
        Task = $t.TaskName
        State = [string]$t.State
        NextIso = if ($i -and $i.NextRunTime) { $i.NextRunTime.ToString("yyyy-MM-dd HH:mm") } else { "OnBoot/Event" }
        LastIso = if ($i -and $i.LastRunTime -and $i.LastRunTime.Year -gt 2000) { $i.LastRunTime.ToString("MM-dd HH:mm") } else { "Never" }
        LastCode = if ($i) { $i.LastTaskResult } else { -1 }
        Args = if ($a) { [string]$a.Arguments } else { "" }
    }
}
$out | ConvertTo-Json -Depth 3 | Set-Content -Path "C:\Users\toome\OneDrive\Desktop\SovereignCore\reports\schedule_24h_snapshot.json" -Encoding UTF8
