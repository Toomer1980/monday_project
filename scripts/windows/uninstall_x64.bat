%~d0
cd  %~dp0
Setup.exe -uninstall -s

reg delete "HKEY_LOCAL_MACHINE\SOFTWARE\ASUS\ArmouryHttp\AC_DenoiseAI" /f
@echo Done