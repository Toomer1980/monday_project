ECHO off
pushd %~dp0

CLS
SETLOCAL EnableDelayedExpansion

REM ====================================================================================================
msiexec.exe /qn /norestart /x {167A9DAC-ED7E-42CC-9A58-9E7A0C24B91F}
msiexec.exe /quiet /norestart /i "Package\ASUSHotplugController.msi"

msiexec.exe /qn /norestart /x {0B5C9E38-9A23-45BD-8462-1A10566869DD}
msiexec.exe /qn /norestart /x {EAA11E50-08F8-4014-AA24-166AC5FD2DCE}
msiexec.exe /quiet /norestart /i "Package\AsusMonitorCtrlSetup.msi"

REM ====================================================================================================
pnputil -i -a .\VirtualDriver\AsusVirtualDevice.inf
pnputil -i -a .\Touchpad\AsusPTPFilter.inf
pnputil -i -a .\Consumer_Keyboard\AsusConsumerDevFilter.inf
pnputil -i -a .\Consumer_Keyboard\AsusKeyboardFilter.inf

:Variable
REM ====================================================================================================
SET ItemVersion=1.0
SET ItemName=Disconnected Standby Setting
SET ItemPath=%SYSTEMROOT%\%ItemName%
REM ====================================================================================================

:Job
REM ====================================================================================================
POWERCFG /SETACVALUEINDEX SCHEME_CURRENT SUB_NONE CONNECTIVITYINSTANDBY 0
POWERCFG /SETDCVALUEINDEX SCHEME_CURRENT SUB_NONE CONNECTIVITYINSTANDBY 0

:End
CALL :RegAdd

GOTO :eof
REM ====================================================================================================

:RegAdd
REM ====================================================================================================
SET RegKey=HKEY_LOCAL_MACHINE\SOFTWARE\ASUS\%ItemName%
SET RegName=DisplayVersion
SET RegValue=%ItemVersion%

REG ADD "%RegKey%" /V %RegName% /T REG_SZ /D %RegValue% /F /REG:64

GOTO :eof
REM ====================================================================================================
