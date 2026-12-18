_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import asyncio
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

PDIR = r"C:\Users\toome\Desktop\SovereignCore"


def ensure_edge_tts():
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "edge-tts"])
            return True
        except Exception:
            return False


def find_elevenlabs_key(pdir=PDIR):
    env_p = os.path.join(pdir, ".env")
    if os.path.exists(env_p):
        for ln in open(env_p, "r", encoding="utf-8", errors="ignore"):
            if ln.strip().startswith("ELEVENLABS_API_KEY="):
                val = ln.split("=", 1)[1].strip().strip('"').strip("'")
                if val and len(val) >= 20 and "PASTE" not in val.upper():
                    return val
    desk = os.path.join(os.path.expanduser("~"), "Desktop")
    for pat in ("*eleven*api*.txt", "*elevenlab*.txt"):
        for fp in glob.glob(os.path.join(desk, pat)):
            try:
                raw = open(fp, "r", encoding="utf-8", errors="ignore").read().strip()
                m = re.search(r'(sk_[A-Za-z0-9]{20,}|[a-f0-9]{32})', raw)
                if m:
                    return m.group(1)
            except Exception:
                pass
    return ""


def synth_elevenlabs(text, raw_mp3, api_key, voice_id="pNInz6obpgDQGcFmaJgB"):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.48,
            "similarity_boost": 0.78,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        audio_bytes = resp.read()
        if len(audio_bytes) < 1000:
            raise RuntimeError("ElevenLabs returned empty audio")
        with open(raw_mp3, "wb") as f:
            f.write(audio_bytes)
    return "ElevenLabs (eleven_multilingual_v2 / Studio Adam)"


async def _edge_tts_save(text, raw_mp3, voice, rate, pitch):
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(raw_mp3)


def synth_edge_neural(text, raw_mp3, voice="en-US-AndrewMultilingualNeural"):
    if not ensure_edge_tts():
        raise RuntimeError("edge-tts unavailable")
    candidates = [
        (voice, "-7%", "-2Hz"),
        ("en-US-BrianMultilingualNeural", "-6%", "-2Hz"),
        ("en-US-ChristopherNeural", "-6%", "-2Hz"),
        ("en-US-AriaNeural", "-5%", "-1Hz"),
    ]
    last_err = None
    for v_name, rate, pitch in candidates:
        try:
            asyncio.run(_edge_tts_save(text, raw_mp3, v_name, rate, pitch))
            if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 800:
                return f"Microsoft Neural ({v_name})"
        except Exception as ex:
            last_err = ex
    raise RuntimeError(f"Edge Neural TTS failed: {last_err}")


def master_studio_audio(raw_mp3, out_mp3, with_432hz_bed=True):
    if not shutil.which("ffmpeg"):
        shutil.copy2(raw_mp3, out_mp3)
        return
    if with_432hz_bed:
        filt = (
            "[0:a]highpass=f=65,equalizer=f=140:width_type=h:width=90:g=3.2,"
            "equalizer=f=3200:width_type=h:width=800:g=2.0,"
            "acompressor=threshold=-18dB:ratio=2.5:attack=15:release=180,"
            "aecho=0.8:0.88:28:0.12,loudnorm=I=-15:TP=-1.5:LRA=9[v];"
            "aevalsrc='0.028*sin(2*PI*432*t)+0.015*sin(2*PI*528*t)+0.012*sin(2*PI*216*t)':s=44100[bed];"
            "[v][bed]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]"
        )
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", raw_mp3,
            "-filter_complex", filt,
            "-map", "[out]",
            "-c:a", "libmp3lame", "-b:a", "192k",
            out_mp3,
        ]
    else:
        filt = (
            "highpass=f=65,equalizer=f=140:width_type=h:width=90:g=3.0,"
            "equalizer=f=3200:width_type=h:width=800:g=2.0,"
            "acompressor=threshold=-18dB:ratio=2.5:attack=15:release=180,"
            "loudnorm=I=-15:TP=-1.5:LRA=9"
        )
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", raw_mp3,
            "-af", filt,
            "-c:a", "libmp3lame", "-b:a", "192k",
            out_mp3,
        ]
    res = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    if res.returncode != 0 or not os.path.exists(out_mp3) or os.path.getsize(out_mp3) < 500:
        shutil.copy2(raw_mp3, out_mp3)


def synthesize_cinematic_voice(text, out_mp3, with_432hz_bed=True, pdir=PDIR):
    os.makedirs(os.path.dirname(os.path.abspath(out_mp3)), exist_ok=True)
    raw_mp3 = out_mp3 + ".raw.mp3"
    engine_used = ""

    el_key = find_elevenlabs_key(pdir)
    if el_key:
        try:
            engine_used = synth_elevenlabs(text, raw_mp3, el_key)
        except Exception as ex:
            print(f"[VOICE NOTE] ElevenLabs fallback to Microsoft Neural: {ex}")

    if not engine_used:
        engine_used = synth_edge_neural(text, raw_mp3)

    master_studio_audio(raw_mp3, out_mp3, with_432hz_bed=with_432hz_bed)
    try:
        os.remove(raw_mp3)
    except Exception:
        pass
    return engine_used


if __name__ == "__main__":
    sample_text = sys.argv[1] if len(sys.argv) > 1 else (
        "Welcome to the Oracle Systems Five-D Sanctuary. Breathe in deeply. "
        "Your three-card holographic alignment is now unlocked, revealing a sudden shift toward sovereignty, abundance, and clarity."
    )
    out_file = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PDIR, "static", "audio", "oracle_voice_test.mp3")
    eng = synthesize_cinematic_voice(sample_text, out_file, with_432hz_bed=True)
    print(f"[VOICE PASS] Synthesized via {eng} -> {out_file} ({os.path.getsize(out_file)//1024} KB)")