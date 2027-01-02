cd "%~dp0"
pnputil.exe /add-driver "%~dp0*.inf" /install /subdirs
timeout 3
