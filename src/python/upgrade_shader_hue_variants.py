import os
import py_compile
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH_FP = os.path.join(ROOT, "modules", "nanobanana_4d_shader_engine.py")
shutil.copy2(SH_FP, SH_FP + ".pre_hue.bak")
src = open(SH_FP, encoding="utf-8-sig", errors="replace").read()

changed = False
if "uniform float u_hue;" not in src:
    src = src.replace("uniform int u_mode;", "uniform int u_mode;\nuniform float u_hue;")
    src = src.replace("iridescent(phase)", "iridescent(phase + u_hue)")
    src = src.replace("iridescent(phase + 0.28)", "iridescent(phase + 0.28 + u_hue)")
    src = src.replace("iridescent(tRay * 0.18 + u_time * 0.08 + length(p) * 0.25)",
                      "iridescent(tRay * 0.18 + u_time * 0.08 + length(p) * 0.25 + u_hue)")
    src = src.replace(
        "def render_4k_shader_video(width, height, fps, mode, voice_wav, out_mp4, out_thumb=None, max_sec=None):",
        "def render_4k_shader_video(width, height, fps, mode, voice_wav, out_mp4, out_thumb=None, max_sec=None, hue_shift=0.0):",
    )
    src = src.replace(
        '    if "u_mode" in prog:\n        prog["u_mode"].value = int(mode)',
        '    if "u_mode" in prog:\n        prog["u_mode"].value = int(mode)\n    if "u_hue" in prog:\n        prog["u_hue"].value = float(hue_shift)',
    )
    changed = True

if changed:
    with open(SH_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    py_compile.compile(SH_FP, doraise=True)
    print("  [UPGRADED] nanobanana_4d_shader_engine.py -> supports unique per-episode u_hue palettes.")
else:
    print("  [OK] nanobanana_4d_shader_engine.py already supports u_hue.")
