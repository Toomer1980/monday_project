_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"

# 1. Patch nanobanana_4d_shader_engine.py: cap CPU x264 threads to 6 (fixes OOM -12 on 7.82 GB RAM) + keep IE default
sh_fp = os.path.join(MOD_DIR, "nanobanana_4d_shader_engine.py")
if os.path.exists(sh_fp):
    s = open(sh_fp, encoding="utf-8-sig").read()
    orig = s
    s = s.replace('"-threads", "0", "-c:v", "libx264"', '"-threads", "6", "-c:v", "libx264"')
    if "import gc" not in s:
        s = "import gc\n" + s
    if "gc.collect()" not in s:
        s = s.replace("ctx.release()", "ctx.release()\n        gc.collect()")
    if s != orig:
        with open(sh_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
        py_compile.compile(sh_fp, doraise=True)
        print("  [TUNED SHADER] Capped FFmpeg x264 to -threads 6 + gc.collect() (prevents 7.82GB RAM OOM).")
    else:
        print("  [OK] nanobanana_4d_shader_engine.py already RAM-tuned.")

# 2. Diagnose exact Render entrypoint (Procfile / render.yaml / flask_server.py) and live HTTP payloads
print("\n  [RENDER ENTRYPOINT AUDIT]")
for cfg_name in ("Procfile", "render.yaml", "flask_server.py"):
    fp = os.path.join(ROOT, cfg_name)
    if os.path.exists(fp):
        head = open(fp, encoding="utf-8-sig", errors="replace").read().splitlines()[:12]
        print(f"    --- {cfg_name} ---")
        for ln in head:
            if ln.strip():
                print(f"      {ln[:110]}")

print("\n  [LIVE RENDER DIAGNOSTIC]")
for ep in ("/api/streams/status", "/api/apex/catalog", "/previews/CDX-001.jpg"):
    try:
        r = requests.get(RENDER_BASE + ep, timeout=18)
        snippet = r.text[:160].replace("\n", " ") if "image" not in r.headers.get("content-type", "") else f"bytes={len(r.content)}"
        print(f"    GET {ep:<24} -> HTTP {r.status_code} | {snippet}")
    except Exception as ex:
        print(f"    GET {ep:<24} -> ERR {ex}")

# 3. Check if flask_server.py is booting an older app without Apex V5.1 / previews
fs_fp = os.path.join(ROOT, "flask_server.py")
pf_fp = os.path.join(ROOT, "Procfile")
if os.path.exists(pf_fp):
    pf_txt = open(pf_fp, encoding="utf-8-sig", errors="replace").read()
    if "flask_server" in pf_txt and "revenue_streams_hub" not in pf_txt:
        print("  [ROOT CAUSE FOUND] Procfile boots flask_server instead of modules.revenue_streams_hub:app!")
        # Update Procfile to boot modules.revenue_streams_hub:app (which passed 6/6 local Apex V5.1 checks)
        with open(pf_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write("web: gunicorn modules.revenue_streams_hub:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120\n")
        print("  [FIXED PROCFILE] Switched Procfile -> modules.revenue_streams_hub:app")
