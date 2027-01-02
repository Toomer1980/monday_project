$act = New-ScheduledTaskAction -Execute "C:\Users\toome\AppData\Local\Programs\Python\Python311\pythonw.exe" -Argument '"C:\Users\toome\OneDrive\Desktop\SovereignCore\modules\autonomous_outreach_dispatcher.py" --send --limit 15' -WorkingDirectory "C:\Users\toome\OneDrive\Desktop\SovereignCore"
Set-ScheduledTask -TaskName "SovereignCore_DailyOutreachDispatch" -Action $act | Out-Null
Write-Host "  [SCALED B2B] SovereignCore_DailyOutreachDispatch -> --send --limit 15 (450 leads/mo Base Plan)"
$rep = Get-ScheduledTask -TaskName "SovereignCore_B2B_AutoReplenish_Weekly" -ErrorAction SilentlyContinue
if ($rep) { $a = $rep.Actions | Select-Object -First 1; Write-Host ("  [REPLENISH TASK] " + $a.Execute + " " + $a.Arguments) }
