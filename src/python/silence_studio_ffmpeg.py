import os, py_compile

HDR = (
    "import subprocess as _sv_sp\n"
    "_SV_NOWIN = getattr(_sv_sp, 'CREATE_NO_WINDOW', 0)\n"
    "if _SV_NOWIN and not getattr(_sv_sp, '_sv_studio_nowin', False):\n"
    "    _or, _op, _oc = _sv_sp.run, _sv_sp.Popen, _sv_sp.check_output\n"
    "    _sv_sp.run = lambda *a, **kw: _or(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})\n"
    "    _sv_sp.Popen = lambda *a, **kw: _op(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})\n"
    "    _sv_sp.check_output = lambda *a, **kw: _oc(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})\n"
    "    _sv_sp._sv_studio_nowin = True\n"
)

for fn in ("studio_voice_engine.py", "nanobanana_4d_shader_engine.py", "rebuild_5_tarot_vault_irish_4k.py"):
    fp = os.path.join("modules", fn)
    if not os.path.exists(fp):
        continue
    s = open(fp, encoding="utf-8-sig").read()
    if "_sv_studio_nowin" not in s:
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(HDR + s)
        py_compile.compile(fp, doraise=True)
        print(f"[SILENCED] {fn} -> zero ffmpeg/ffprobe popups")
    else:
        print(f"[OK] {fn} already silent")
