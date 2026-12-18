_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

import argparse
import asyncio
import subprocess
import time
import edge_tts

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
VOICE_DIR = os.path.join(PDIR, "static", "card_voices")
os.makedirs(VOICE_DIR, exist_ok=True)

CARD_SCRIPTS = {
    "the_magician": "The Magician. Take a gentle breath and feel how every skill, late night, and quiet lesson has finally come together. You already hold everything you need in your hands, and the waiting chapter is officially over.",
    "wheel_of_fortune": "Wheel of Fortune. The timing around your work and finances is turning warmly in your favour right now. A genuine opening is arriving, so trust your instinct and step through while the momentum is bright.",
    "the_star": "The Star. Notice how all that old static is finally clearing away. Your intuition is calm, your vision is crystal clear, and the path ahead feels lighter and far more effortless than before.",
    "the_sun": "The Sun. Warmth, unmistakable clarity, and clean abundance stepping straight into view. Everything you built in private is ready to shine now. Explore your personalised reading below to lock in this shift.",
    "the_world": "The World. An exhausting chapter has reached peaceful completion. You are stepping into greater freedom, wider reach, and quiet confidence over what comes next.",
    "ace_of_pentacles": "Ace of Pentacles. A solid new financial seed, offer, or opportunity is placing itself right in front of you. Nurture it steadily and watch it grow.",
    "the_empress": "The Empress. Creative magnetism, ease, and abundance that multiplies naturally when you stop forcing and start flowing with your craft.",
    "the_emperor": "The Emperor. Calm structure, clear boundaries, and steady leadership over the vision you are building.",
    "the_high_priestess": "The High Priestess. Trust that quiet inner knowing you felt long before anyone else saw it. Your intuition is already reading three steps ahead.",
    "the_chariot": "The Chariot. Clear focus, gentle confidence, and smooth forward movement carrying you right past every old delay.",
}


def get_voice_chain(accent):
    if accent.lower().startswith("aus"):
        return ["en-AU-NatashaNeural", "en-IE-EmilyNeural", "en-AU-FreyaNeural", "en-GB-SoniaNeural"]
    return ["en-IE-EmilyNeural", "en-AU-NatashaNeural", "en-AU-FreyaNeural", "en-GB-SoniaNeural"]


def synth_warm_female(text, out_mp3, accent="Irish"):
    voices = get_voice_chain(accent)
    raw_mp3 = out_mp3 + ".raw.mp3"
    used = ""
    for attempt in range(4):
        v = voices[attempt % len(voices)]
        try:
            if os.path.exists(raw_mp3):
                os.remove(raw_mp3)
            async def _gen(vn=v):
                await edge_tts.Communicate(text, voice=vn, rate="-4%", pitch="+0Hz").save(raw_mp3)
            asyncio.run(_gen())
            if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 1500:
                used = v
                break
        except Exception:
            time.sleep(2.0 * (attempt + 1))

    if not used:
        raise RuntimeError(f"Neural TTS failed for {out_mp3}")

    tmp_out = out_mp3 + ".master.mp3"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
        "-i", raw_mp3,
        "-af", "highpass=f=75,equalizer=f=220:width_type=o:w=1.3:g=1.6,equalizer=f=3200:width_type=o:w=1.4:g=-1.2,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:a", "libmp3lame", "-b:a", "192k", tmp_out,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    if res.returncode == 0 and os.path.exists(tmp_out) and os.path.getsize(tmp_out) > 2000:
        os.replace(tmp_out, out_mp3)
    else:
        os.replace(raw_mp3, out_mp3)
    if os.path.exists(raw_mp3):
        os.remove(raw_mp3)
    time.sleep(1.0)
    return used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--accent", type=str, default="Irish", choices=["Irish", "Australian"])
    args = ap.parse_args()
    for slug, text in CARD_SCRIPTS.items():
        out_mp3 = os.path.join(VOICE_DIR, f"{slug}.mp3")
        used = synth_warm_female(text, out_mp3, accent=args.accent)
        print(f"[WARM FEMALE VOICE] {slug}.mp3 -> {used} (0Hz natural timbre)")
    print(f"[VOICE PASS] Rebuilt all {len(CARD_SCRIPTS)} card voices with soft warm {args.accent} female narration!")


if __name__ == "__main__":
    main()
