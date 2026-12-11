import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.render_4k_cinematic_v2 import render_gpu_4k

SHORTS_DIR = os.path.join(ROOT, "deliverables", "tarot_shorts")
os.makedirs(SHORTS_DIR, exist_ok=True)

print("=" * 74)
print(" UPGRADING 9 TAROT SHORTS TO VERTICAL 1080x1920 VOLUMETRIC GPU RENDERS")
print("=" * 74)
for idx in range(9):
    out_mp4 = os.path.join(SHORTS_DIR, f"Tarot_PreRendered_{idx:02d}.mp4")
    render_gpu_4k(out_mp4, duration_sec=20, width=1080, height=1920, fps=24, seed=10.0 + float(idx))
print("=" * 74)
