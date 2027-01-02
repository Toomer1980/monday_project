import subprocess as _sv_sp
_SV_NOWIN = getattr(_sv_sp, 'CREATE_NO_WINDOW', 0)
if _SV_NOWIN and not getattr(_sv_sp, '_sv_studio_nowin', False):
    _or, _op, _oc = _sv_sp.run, _sv_sp.Popen, _sv_sp.check_output
    _sv_sp.run = lambda *a, **kw: _or(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})
    _sv_sp.Popen = lambda *a, **kw: _op(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})
    _sv_sp.check_output = lambda *a, **kw: _oc(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})
    _sv_sp._sv_studio_nowin = True
import asyncio
import os
import shutil
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")

VOICES = {
    "ie": ("en-IE-EmilyNeural", "-7%", "-2Hz", "Irish Soft Warm (Emily)"),
    "za": ("en-ZA-LeahNeural",  "-6%", "-2Hz", "South African Warm (Leah)"),
}


def load_env(key, default=""):
    v = os.environ.get(key, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == key:
                    return val.strip().strip('"').strip("'")
    return default


def get_duration(ffprobe, fp):
    r = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fp],
        capture_output=True, text=True, timeout=15,
    )
    try:
        return max(1.0, float((r.stdout or "1").strip()))
    except Exception:
        return 10.0


async def _edge_synth(text, voice, rate, pitch, out_mp3):
    import edge_tts
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(out_mp3)


def _elevenlabs_synth(text, api_key, voice_id, out_mp3):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    hdrs = {"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.48, "similarity_boost": 0.78, "style": 0.35, "use_speaker_boost": True},
    }
    r = requests.post(url, headers=hdrs, json=payload, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs HTTP {r.status_code}: {r.text[:140]}")
    with open(out_mp3, "wb") as f:
        f.write(r.content)
    return True


def master_voice_with_432_bed(dry_mp3, out_wav, out_mp3, ffmpeg, ffprobe, base_hz=432.0):
    raw_dur = get_duration(ffprobe, dry_mp3)
    total_dur = round(raw_dur + 3.0, 2)
    bed_wav = out_wav + ".bed.wav"
    clean_v_wav = out_wav + ".vox.wav"

    # Step A: Broadcast close-mic warmth chain (kills metallic harshness & choppiness)
    vox_fx = (
        "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.18,"
        "adelay=350|350,"
        "highpass=f=75,"
        "equalizer=f=210:t=q:w=1.1:g=2.4,"
        "equalizer=f=3000:t=q:w=1.4:g=2.0,"
        "highshelf=f=7200:g=-2.8,"
        "acompressor=threshold=-20dB:ratio=2.4:attack=18:release=180:makeup=2,"
        "aecho=0.82:0.86:24:0.05,"
        "apad=pad_dur=2.6,"
        "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
    )
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", dry_mp3, "-af", vox_fx, "-t", str(total_dur), clean_v_wav],
        check=True,
    )

    # Step B: Velvet 432Hz + 216Hz + fifth (324Hz) stereo harmonic bed, low-passed softly
    fade_out_st = max(0.5, total_dur - 2.2)
    bed_fc = (
        f"sine=frequency={base_hz}:sample_rate=48000:duration={total_dur}[s1];"
        f"sine=frequency={base_hz * 0.5}:sample_rate=48000:duration={total_dur}[s2];"
        f"sine=frequency={base_hz * 0.75}:sample_rate=48000:duration={total_dur}[s3];"
        f"sine=frequency={base_hz + 2.0}:sample_rate=48000:duration={total_dur}[s4];"
        "[s1]volume=0.045[v1];[s2]volume=0.055[v2];[s3]volume=0.030[v3];[s4]volume=0.025[v4];"
        "[v1][v2][v3][v4]amix=inputs=4:normalize=0,"
        "lowpass=f=680,"
        "aecho=0.8:0.9:110|230:0.18|0.12,"
        f"afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out_st}:d=2.2,"
        "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[bed]"
    )
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={total_dur}",
         "-filter_complex", bed_fc, "-map", "[bed]", "-t", str(total_dur), bed_wav],
        check=True,
    )

    # Step C: Sidechain duck bed beneath her voice + normalize to broadcast -14 LUFS
    mix_fc = (
        "[0:a]asplit=2[v_sc][v_mix];"
        "[1:a][v_sc]sidechaincompress=threshold=0.035:ratio=6:attack=35:release=480:makeup=1[pad_d];"
        "[v_mix][pad_d]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000[aout]"
    )
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", clean_v_wav, "-i", bed_wav,
         "-filter_complex", mix_fc, "-map", "[aout]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out_wav],
        check=True,
    )
    if out_mp3:
        subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", out_wav, "-c:a", "libmp3lame", "-b:a", "256k", out_mp3],
            check=True,
        )

    for tmp_f in (bed_wav, clean_v_wav):
        if os.path.exists(tmp_f):
            try:
                os.remove(tmp_f)
            except Exception:
                pass
    return get_duration(ffprobe, out_wav)


def synthesize_master_voice(text, accent="ie", out_wav="", out_mp3="", base_hz=432.0):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg / ffprobe not found in PATH.")

    voice_id, rate, pitch, label = VOICES.get(accent, VOICES["ie"])
    dry_mp3 = out_wav + ".dry.mp3"
    engine_used = f"edge-tts ({label})"

    el_key = load_env("ELEVENLABS_API_KEY")
    el_vid = load_env("ELEVENLABS_VOICE_ID")
    if el_key and el_vid and os.environ.get("USE_EDGE_ONLY") != "1":
        try:
            _elevenlabs_synth(text, el_key, el_vid, dry_mp3)
            engine_used = f"ElevenLabs ({el_vid[:8]}...)"
        except Exception as ex:
            print(f"  [VOICE FALLBACK] ElevenLabs failed ({str(ex)[:80]}); using {engine_used}")
            asyncio.run(_edge_synth(text, voice_id, rate, pitch, dry_mp3))
    else:
        asyncio.run(_edge_synth(text, voice_id, rate, pitch, dry_mp3))

    dur = master_voice_with_432_bed(dry_mp3, out_wav, out_mp3, ffmpeg, ffprobe, base_hz=base_hz)
    if os.path.exists(dry_mp3):
        try:
            os.remove(dry_mp3)
        except Exception:
            pass
    print(f"  [VOICE MASTERED] {engine_used} | {dur:.2f}s | -14 LUFS 48kHz -> {out_mp3 or out_wav}")
    return dur, engine_used
