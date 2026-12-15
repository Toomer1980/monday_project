%~d0
cd  %~dp0
Setup.exe -s

reg add "HKEY_LOCAL_MACHINE\SOFTWARE\ASUS\ArmouryHttp\AC_DenoiseAI" /v DisplayVersion /t REG_SZ /d 3.2.0 /f
echo %ERRORLEVEL%
@echo Done