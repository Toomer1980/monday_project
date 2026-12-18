import glob
import importlib
import os
import py_compile
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
COG_FP = os.path.join(ROOT, "modules", "sovereign_cognitive_agent.py")
TIK_FP = os.path.join(ROOT, "modules", "fill_official_tiktok_template.py")
PREV_ROOT = os.path.join(ROOT, "static", "previews")
PREV_MOD = os.path.join(ROOT, "modules", "static", "previews")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")

os.makedirs(PREV_ROOT, exist_ok=True)
os.makedirs(PREV_MOD, exist_ok=True)

print("=" * 78)
print(" [1/2] BUILDING 8/8 VERIFIED PREVIEW JPGs & SWITCHING TO /media/previews/")
print("=" * 78)

ffmpeg = shutil.which("ffmpeg")
try:
    from PIL import Image
except ImportError:
    Image = None

# A. Ensure vault_ep06.jpg and vault_ep07.jpg exist (convert PNG thumb or extract crisp 4K frame from MP4)
vault_mp4s = sorted(glob.glob(os.path.join(VAULT_DIR, "*.mp4")))
ep_targets = [
    ("vault_ep06.jpg", "Week_06_Sovereign_Alignment_THUMB.png", "Week_06", 0),
    ("vault_ep07.jpg", "Week_07_Sovereign_Alignment_THUMB.png", "Week_07", 1),
]
for dst_name, png_name, wk_hint, fallback_idx in ep_targets:
    dst_fp = os.path.join(PREV_ROOT, dst_name)
    if os.path.exists(dst_fp) and os.path.getsize(dst_fp) > 5000:
        continue
    png_fp = os.path.join(THUMB_DIR, png_name)
    if Image is not None and os.path.exists(png_fp):
        Image.open(png_fp).convert("RGB").save(dst_fp, "JPEG", quality=92)
        print(f"  [BUILT FROM PNG] {dst_name}")
        continue
    # Extract a crisp frame from matching 4K vault MP4
    mp4_match = next((m for m in vault_mp4s if wk_hint.lower() in os.path.basename(m).lower()), None)
    if not mp4_match and fallback_idx < len(vault_mp4s):
        mp4_match = vault_mp4s[fallback_idx]
    if ffmpeg and mp4_match:
        subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "00:00:08", "-i", mp4_match, "-vframes", "1", "-vf", "scale=1280:-2", "-q:v", "2", dst_fp],
            check=False,
        )
        if os.path.exists(dst_fp) and os.path.getsize(dst_fp) > 5000:
            print(f"  [EXTRACTED 4K FRAME] {dst_name} <- {os.path.basename(mp4_match)}")

# B. Copy all 8 JPGs into BOTH static/previews/ and modules/static/previews/
needed = ["CDX-001.jpg", "CDX-002.jpg", "CDX-003.jpg", "CDX-004.jpg", "CDX-005.jpg", "CDX-006.jpg", "vault_ep06.jpg", "vault_ep07.jpg"]
ready = 0
for fn in needed:
    src_fp = os.path.join(PREV_ROOT, fn)
    if not os.path.exists(src_fp):
        bak_fp = os.path.join(r"C:\SovereignCore_Backup\static\previews", fn)
        if os.path.exists(bak_fp):
            shutil.copy2(bak_fp, src_fp)
    if os.path.exists(src_fp) and os.path.getsize(src_fp) > 2000:
        shutil.copy2(src_fp, os.path.join(PREV_MOD, fn))
        ready += 1
        print(f"  [VERIFIED JPG] {fn:<16} ({round(os.path.getsize(src_fp)/1024, 1)} KB)")
    else:
        print(f"  [MISSING JPG]  {fn}")

# C. Patch revenue_streams_hub.py to serve /media/previews/<filename> (zero collision with Flask's /static/)
src = open(HUB_FP, encoding="utf-8-sig").read()
src = src.replace("/static/previews/", "/media/previews/")

old_route_block = '''    if "_serve_sovereign_previews_v3" not in flask_app.view_functions:
        @flask_app.route("/media/previews/<path:filename>", endpoint="_serve_sovereign_previews_v3")
        def _serve_sovereign_previews_v3(filename):
            return _sfd(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "previews"), filename)'''

new_route_block = '''    if "_serve_sovereign_previews_v3" not in flask_app.view_functions:
        @flask_app.route("/media/previews/<path:filename>", endpoint="_serve_sovereign_previews_v3")
        def _serve_sovereign_previews_v3(filename):
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            for cand in (os.path.join(base_dir, "static", "previews"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "previews")):
                if os.path.exists(os.path.join(cand, filename)):
                    return _sfd(cand, filename)
            return ("Not Found", 404)'''

if old_route_block in src:
    src = src.replace(old_route_block, new_route_block, 1)

with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
    f.write(src)
py_compile.compile(HUB_FP, doraise=True)

# D. Update cognitive agent and TikTok template script to also use /media/previews/
for fp in (COG_FP, TIK_FP):
    if os.path.exists(fp):
        txt = open(fp, encoding="utf-8-sig").read()
        if "/static/previews/" in txt:
            txt = txt.replace("/static/previews/", "/media/previews/")
            with open(fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)
            py_compile.compile(fp, doraise=True)

# E. Local Flask test_client check (must return HTTP 200 on all 8 preview URLs)
sys.path.insert(0, ROOT)
mod = importlib.import_module("modules.revenue_streams_hub")
cli = mod.app.test_client()
ok_local = 0
for fn in needed:
    r = cli.get(f"/media/previews/{fn}")
    if r.status_code == 200 and len(r.data) > 2000:
        ok_local += 1
print(f"  [LOCAL FLASK VERIFY] {ok_local}/8 /media/previews/*.jpg returned HTTP 200 | LocalReady={ready}/8")
