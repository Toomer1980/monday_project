ECHO off
cls
setlocal EnableDelayedExpansion

:Variable
REM ====================================================================================================
SET ItemVersion=8.0.0
SET ItemName=Taskbar
SET ItemPath=C:\Preload64\Patch\AsPinTaskBar
REM ====================================================================================================

REM ====================================================================================================
:Job
IF EXIST "%~dp0%ItemName%" (
	ECHO ...Updating %ItemName% Directory...
	IF EXIST "%ItemPath%" (
		RD /S /Q "%ItemPath%"
	) 	
	MD "%ItemPath%"	
	ROBOCOPY "%~dp0%ItemName%" "%ItemPath%" /E /XF *.md5
)

IF EXIST "%ItemPath%" (
	CALL :RegAdd
)

GOTO :eof
REM ====================================================================================================

: RegAdd
REM ====================================================================================================
set RegKey=HKEY_LOCAL_MACHINE\SOFTWARE\ASUS\%ItemName%
set RegName=DisplayVersion
set RegValue=%ItemVersion%

reg add "%RegKey%" /v %RegName% /t REG_SZ /d %RegValue% /f /reg:64

GOTO :eof
REM ====================================================================================================