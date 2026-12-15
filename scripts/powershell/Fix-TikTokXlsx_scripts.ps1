$Root = "C:\Users\toome\OneDrive\Desktop\SovereignCore"
Set-Location -Path $Root
python "modules\fix_tiktok_xlsx_import.py"
Start-Process explorer.exe -ArgumentList "/select,`"$Root\deliverables\tiktok_shop_cdx001_cdx006_fixed.xlsx`""
