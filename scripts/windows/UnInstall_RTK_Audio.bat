@echo off
call :setting
Set keyword=hdxrtapoext.CAT
call :uninstall

Set keyword=hdxrtext.cat
call :uninstall

Set keyword=ovwrap2.cat
call :uninstall

Set keyword=hdxrt.cat
call :uninstall

Set keyword=realtekapo2.cat
call :uninstall

Set keyword=realtekasio.cat
call :uninstall

Set keyword=realtekhsa.cat
call :uninstall

Set keyword=realtekservice.cat
call :uninstall

Set keyword=realtekapo.cat
call :uninstall

Set keyword=ovwrapn.cat
call :uninstall

Set keyword=intcdmicext.cat
call :uninstall

Set keyword=intcdmicext_intc.cat
call :uninstall

Set keyword=hdxrtapoext.cat
call :uninstall



::Please do not change below==================================================================================================================================
goto :end


:uninstall
if %keyword%NOkeyword==NOkeyword goto :skip_u

find /i "%keyword%" C:\Windows\INF\oem*.inf

if %errorlevel% GEQ 1 echo %date% %time% Driver keyword [%keyword%] cannot be found under C:\Windows\INF\oem*.inf on the unit. Skip
if %errorlevel% GEQ 1 goto :skip_u

echo %date% %time% Pnputil to uninstall driver related with [%keyword%] 

powershell -command "ls -r -path C:\windows\inf -filter oem*.inf | ?{$_ | select-string -pattern '%keyword%' -simplematch} | select -exp name | foreach($_) { pnputil /delete-driver $_ /force /uninstall }"

:skip_u
 
Set keyword=

exit /b



:uninstallUWP
if %UWPkeyword%NOkeyword==NOkeyword goto :skip_u_uwp


echo %date% %time% Uninstall UWPAPP related with [%UWPkeyword%] 

powershell -command "get-appxpackage *%UWPkeyword%* | remove-appxpackage -AllUsers"

:skip_u_uwp

Set UWPkeyword=

exit /b


:setting
title %~n0
cd /d "%~dp0"
exit /b

:end
timeout 3
