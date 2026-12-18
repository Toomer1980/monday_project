import gc
import os
import shutil
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.studio_voice_engine import synthesize_master_voice
from modules.nanobanana_4d_shader_engine import render_4k_shader_video

VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
TMP_DIR   = os.path.join(ROOT, "logs", "studio_4k_tmp")
BAK_DIR   = os.path.join(ROOT, "backups", "legacy_tarot_vault_bak")
os.makedirs(THUMB_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(BAK_DIR, exist_ok=True)

EPISODES = [
    ("Week_07_Divine_Timing.mp4", "Week_07_Divine_Timing_THUMB.png", 528.0,
     "Take a slow breath... and let the pace soften right here. Nothing meaningful arrives by force. "
     "Watch every four dimensional arc fold cleanly into place as the geometry aligns on a warm five hundred and twenty eight hertz field. "
     "Tell me in the comments what shift you are noticing this week."),
    ("Week_11_Karmic_Harvest.mp4", "Week_11_Karmic_Harvest_THUMB.png", 963.0,
     "Look closely at the golden core... everything you have been building quietly behind the scenes is returning to you in visible form. "
     "Calculated live in native four K over a calm nine hundred and sixty three hertz harmonic resonance. "
     "Drop a comment if you are stepping into your harvest season, and subscribe for the next master."),
    ("Week_12_Intuitive_Breakthrough.mp4", "Week_12_Intuitive_Breakthrough_THUMB.png", 432.0,
     "Notice how clear the signal becomes the moment the noise drops away. "
     "This four dimensional manifold folds liquid obsidian, cyan, and gold in real time on a grounded four hundred and thirty two hertz bed. "
     "Save this for your next deep focus session and tell me which color palette to fold next."),
    ("Week_13_Abundance_Magnet.mp4", "Week_13_Abundance_Magnet_THUMB.png", 528.0,
     "Watch the light draw inward toward the center... steady, deliberate, and completely unhurried. "
     "Precision creates momentum, and momentum compounds. Rendered live in native four K with five hundred and twenty eight hertz mastering. "
     "Explore the interactive four D stage in the description, and use code APEX10 on limited collector drops."),
    ("Week_14_Clearing_Blockages.mp4", "Week_14_Clearing_Blockages_THUMB.png", 639.0,
     "Let every leftover distraction fall away as the geometry opens outward. "
     "What felt tangled a week ago simplifies the moment you view it from one dimension higher. "
     "Paired with a clean six hundred and thirty nine hertz harmonic field. Comment your favorite frequency below."),
]

def main():
    fps = 30
    limit = 5
    for i, a in enumerate(sys.argv):
        if a == "--fps" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            fps = int(sys.argv[i + 1])
        if a == "--limit" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            limit = int(sys.argv[i + 1])
    for mp4_name, thumb_name, hz, script in EPISODES[:limit]:
        dst_mp4 = os.path.join(VAULT_DIR, mp4_name)
        dst_th  = os.path.join(THUMB_DIR, thumb_name)
        if os.path.exists(dst_mp4) and not os.path.exists(os.path.join(BAK_DIR, mp4_name)):
            shutil.copy2(dst_mp4, os.path.join(BAK_DIR, mp4_name))
        wav_fp = os.path.join(TMP_DIR, mp4_name + ".ie.wav")
        jpg_th = os.path.join(TMP_DIR, mp4_name + ".thumb.jpg")
        synthesize_master_voice(script, accent="ie", out_wav=wav_fp, out_mp3="", base_hz=hz)
        render_4k_shader_video(3840, 2160, fps, mode=0, voice_wav=wav_fp, out_mp4=dst_mp4, out_thumb=jpg_th)
        if os.path.exists(jpg_th):
            Image.open(jpg_th).convert("RGB").save(dst_th, "PNG", optimize=True)
            print(f"  [CLEAN THUMB] {thumb_name} updated.")
        if os.path.exists(wav_fp):
            try:
                os.remove(wav_fp)
            except Exception:
                pass
        gc.collect()
    print("[COMPLETE] Legacy purple-tarot vault episodes replaced with Irish V2 4K masters.")

if __name__ == "__main__":
    main()
