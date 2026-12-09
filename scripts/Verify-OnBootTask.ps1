$act = New-ScheduledTaskAction -Execute "C:\Users\toome\AppData\Local\Programs\Python\Python311\pythonw.exe" -Argument '"C:\Users\toome\OneDrive\Desktop\SovereignCore\modules\onboot_port8010_guard.py" --chain "C:\Users\toome\OneDrive\Desktop\SovereignCore\modules\onboot_bootstrap.py"' -WorkingDirectory "C:\Users\toome\OneDrive\Desktop\SovereignCore"
$t1 = New-ScheduledTaskTrigger -AtStartup
$t2 = New-ScheduledTaskTrigger -AtLogOn
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "SovereignCore_OnBoot_Bootstrap" -Action $act -Trigger @($t1, $t2) -Settings $set -RunLevel Highest -Force | Out-Null
Write-Host "[PASS] Hardened SovereignCore_OnBoot_Bootstrap (AtStartup + AtLogOn + RestartCount=3 + Port 8010 Guard)"
