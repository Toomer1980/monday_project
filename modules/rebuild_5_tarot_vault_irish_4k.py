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
TMP_DIR = os.path.join(ROOT, "logs", "studio_4k_tmp")
BAK_DIR = os.path.join(ROOT, "backups", "legacy_tarot_vault_bak")
os.makedirs(THUMB_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(BAK_DIR, exist_ok=True)

EPISODES = [
    (
        "Week_07_Divine_Timing.mp4",
        "Week_07_Divine_Timing_THUMB.png",
        528.0,
        "Take a slow breath... and let the pace soften right here. "
        "Nothing meaningful arrives by force. Watch how every four dimensional arc in front of you "
        "folds cleanly into place at the exact instant the geometry aligns... "
        "carried on a warm five hundred and twenty eight hertz harmonic field. "
        "Stay with the rhythm for a few seconds... and tell me in the comments what shift you are noticing this week.",
    ),
    (
        "Week_11_Karmic_Harvest.mp4",
        "Week_11_Karmic_Harvest_THUMB.png",
        963.0,
        "Look closely at the golden core... everything you have been building quietly behind the scenes "
        "starts returning to you in visible form right now. "
        "Every line you see here is calculated live in native four K... "
        "moving with a calm nine hundred and sixty three hertz harmonic resonance. "
        "Drop a comment if you are stepping into your harvest season... and subscribe for the next four dimensional master.",
    ),
    (
        "Week_12_Intuitive_Breakthrough.mp4",
        "Week_12_Intuitive_Breakthrough_THUMB.png",
        432.0,
        "Notice how clear the signal becomes the moment the noise drops away. "
        "This four dimensional manifold folds liquid obsidian, cyan, and gold in real time... "
        "tuned to a grounded four hundred and thirty two hertz bed so your focus locks straight in. "
        "Save this clip for your next deep work session... and tell me which color palette you want rendered next.",
    ),
    (
        "Week_13_Abundance_Magnet.mp4",
        "Week_13_Abundance_Magnet_THUMB.png",
        528.0,
        "Watch the light draw inward toward the center... steady, deliberate, and completely unhurried. "
        "Precision creates momentum, and momentum compounds. "
        "Rendered live in native four K on our Oracle Systems shader engine with five hundred and twenty eight hertz audio mastering. "
        "Check the interactive four D stage in the description... and use code APEX10 on our limited collector drops.",
    ),
    (
        "Week_14_Clearing_Blockages.mp4",
        "Week_14_Clearing_Blockages_THUMB.png",
        639.0,
        "Let every leftover distraction fall away as the geometry opens outward. "
        "What felt tangled a week ago simplifies when you view it from one dimension higher. "
        "Paired with a clean six hundred and thirty nine hertz harmonic field and broadcast vocal mastering. "
        "Comment your favorite frequency below... and subscribe to catch every new four K release.",
    ),
]


def main():
    fps = 30
    limit = 5
    for i, a in enumerate(sys.argv):
        if a == "--fps" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            fps = int(sys.argv[i + 1])
        if a == "--limit" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            limit = int(sys.argv[i + 1])

    print("=" * 78)
    print(f" REBUILDING LEGACY PURPLE-TAROT VAULT EPS -> IRISH V2 4K SHADER ({fps}fps)")
    print("=" * 78)
    for mp4_name, thumb_name, hz, script in EPISODES[:limit]:
        dst_mp4 = os.path.join(VAULT_DIR, mp4_name)
        dst_th = os.path.join(THUMB_DIR, thumb_name)
        if os.path.exists(dst_mp4):
            bak_fp = os.path.join(BAK_DIR, mp4_name)
            if not os.path.exists(bak_fp):
                shutil.copy2(dst_mp4, bak_fp)
        wav_fp = os.path.join(TMP_DIR, mp4_name + ".ie.wav")
        jpg_th = os.path.join(TMP_DIR, mp4_name + ".thumb.jpg")
        synthesize_master_voice(script, accent="ie", out_wav=wav_fp, out_mp3="", base_hz=hz)
        render_4k_shader_video(3840, 2160, fps, mode=0, voice_wav=wav_fp, out_mp4=dst_mp4, out_thumb=jpg_th)
        if os.path.exists(jpg_th):
            Image.open(jpg_th).convert("RGB").save(dst_th, "PNG", optimize=True)
            print(f"  [CLEAN THUMB] {thumb_name} updated (zero legacy tarot clash).")
        if os.path.exists(wav_fp):
            try:
                os.remove(wav_fp)
            except Exception:
                pass
        gc.collect()
    print("=" * 78)
    print(" [COMPLETE] Legacy purple-tarot vault episodes replaced with Irish V2 4K masters.")
    print("=" * 78)


if __name__ == "__main__":
    main()
