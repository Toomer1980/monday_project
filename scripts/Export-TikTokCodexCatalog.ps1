$Root = "C:\Users\toome\OneDrive\Desktop\SovereignCore"
Set-Location -Path $Root
python "modules\export_tiktok_codex_catalog.py"
Start-Process explorer.exe -ArgumentList "/select,`"$Root\deliverables\tiktok_shop_cdx001_cdx006_bulk_import.xlsx`""
