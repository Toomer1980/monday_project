@echo off
net session >nul 2>&1
if %errorLevel% == 0 (
	start /wait Powershell.exe -ExecutionPolicy Bypass -Command "& '%~dp0DTS_install_executor.ps1'"
) else (
	start /wait PowerShell.exe -ExecutionPolicy Bypass -Command "& {Start-Process PowerShell -ArgumentList '-ExecutionPolicy Bypass -File ""%~dp0DTS_install_executor.ps1""' -Verb RunAs}"
)

reg add "HKEY_LOCAL_MACHINE\SOFTWARE\ASUS\DTS_Audio_driver" /v DisplayVersion /t REG_SZ /d 1.14.2.0 /f
                                                                                                 
@echo Done
exit 0
