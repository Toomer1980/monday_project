import datetime
import py_compile
import shutil
from pathlib import Path

engine = Path(r"C:\Users\toome\Desktop\SovereignCore\Talent_Launch_2026\talent_prod_engine.py")
text = engine.read_text(encoding="utf-8")

if "agency_portfolios_manifest.json" not in text:
    shutil.copy2(engine, engine.with_name(f"{engine.name}.{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"))

    old_call = '            msg = compose_agency_email(cfg, ag, valid_live_photos, default_hook)'
    new_call = '''            _mpath = ROOT / "06_SUBMISSION_PACKETS" / "Agency_Portfolios" / "agency_portfolios_manifest.json"
            _ag_hook = default_hook
            _ag_port = None
            if _mpath.exists():
                try:
                    _mdata = json.loads(_mpath.read_text(encoding="utf-8")).get("portfolios", {})
                    if ag["name"] in _mdata:
                        _ag_hook = _mdata[ag["name"]].get("email_hook") or default_hook
                        _cand = Path(_mdata[ag["name"]].get("html_path", ""))
                        if _cand.exists():
                            _ag_port = _cand
                except Exception:
                    pass
            msg = compose_agency_email(cfg, ag, valid_live_photos, _ag_hook)
            if _ag_port is not None:
                msg.add_attachment(_ag_port.read_bytes(), maintype="text", subtype="html", filename=_ag_port.name)'''

    if old_call in text:
        text = text.replace(old_call, new_call, 1)
        engine.write_text(text, encoding="utf-8")
        py_compile.compile(str(engine), doraise=True)
        print("[PATCHED] talent_prod_engine.py now dispatches unique per-agency pitch + tailored HTML portfolio.")
    else:
        print("[INFO] Could not locate compose_agency_email call; keeping existing engine.")
else:
    print("[OK] Tailored per-agency dispatch already active.")