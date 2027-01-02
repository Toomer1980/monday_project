import subprocess as _sv_sp
_SV_NOWIN = getattr(_sv_sp, 'CREATE_NO_WINDOW', 0)
if _SV_NOWIN and not getattr(_sv_sp, '_sv_studio_nowin', False):
    _or, _op, _oc = _sv_sp.run, _sv_sp.Popen, _sv_sp.check_output
    _sv_sp.run = lambda *a, **kw: _or(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})
    _sv_sp.Popen = lambda *a, **kw: _op(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})
    _sv_sp.check_output = lambda *a, **kw: _oc(*a, **{**kw, 'creationflags': kw.get('creationflags', _SV_NOWIN)})
    _sv_sp._sv_studio_nowin = True
import gc
import array
import base64
import json
import os
import shutil
import subprocess
import sys
import time
import wave
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.studio_voice_engine import load_env, synthesize_master_voice

OUT_DIR = os.path.join(ROOT, "deliverables", "studio_4k_v1")
TMP_DIR = os.path.join(ROOT, "logs", "studio_4k_tmp")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

# Natural, conversational cadence script (ellipses/commas create velvet pauses ? zero choppy robot delivery)
FLAGSHIP_SCRIPT_LONG = (
    "Pause for just a second... and look closely at what you are seeing right now. "
    "Most visuals online are flat loops, stretched across a screen, pretending to feel deep. "
    "What is unfolding here... is calculated live, pixel by pixel, in four spatial dimensions... "
    "folding light through iridescent obsidian, electric cyan, and liquid gold... "
    "synchronized directly to the breath of this voice, and a warm four hundred and thirty two hertz field. "
    "No borrowed stock footage. No recycled templates. Just living mathematics... rendered in native four K. "
    "If you caught the shift right there... stay with it for a moment... "
    "and tell me in the comments which color frequency you want us to fold next."
)

FLAGSHIP_SCRIPT_SHORT = (
    "Don't blink... you are watching real four dimensional geometry fold itself in native four K. "
    "Notice how the gold core breathes with my voice? "
    "Every iridescent ripple is raymarched live on a single four gigabyte laptop GPU... "
    "no stock clips, no flat loops. "
    "Comment your two favorite colors below... and I might render your custom frequency next."
)

VERT_SHADER = """
#version 330
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

# Ultra-clean thin-film pearlescent liquid-glass 4D-to-3D raymarched shader
FRAG_SHADER = """
#version 330
in vec2 v_uv;
out vec4 fragColor;

uniform float u_time;
uniform vec2 u_res;
uniform float u_audio;
uniform int u_mode;
uniform float u_hue;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

// Iridescent soap-bubble / pearlescent liquid-metal thin-film spectrum
vec3 iridescent(float t) {
    vec3 a = vec3(0.45, 0.48, 0.60);
    vec3 b = vec3(0.55, 0.52, 0.45);
    vec3 c = vec3(1.00, 1.00, 1.00);
    vec3 d = vec3(0.00, 0.16, 0.36);
    vec3 col = a + b * cos(6.28318 * (c * t + d));
    // Bias luxuriously toward electric cyan, royal violet, obsidian pearl & molten gold
    vec3 gold = vec3(1.0, 0.80, 0.28);
    vec3 cyan = vec3(0.20, 0.78, 1.00);
    vec3 viol = vec3(0.68, 0.34, 1.00);
    float w = 0.5 + 0.5 * sin(t * 6.28318);
    vec3 tri = mix(mix(cyan, viol, smoothstep(0.15, 0.65, fract(t))), gold, pow(w, 4.0));
    return mix(col, tri, 0.62);
}

float smin(float a, float b, float k) {
    float h = max(k - abs(a - b), 0.0) / k;
    return min(a, b) - h * h * k * 0.25;
}

// 4D-projected sculptural hyper-manifold SDF
float mapScene(vec3 p, out float matId) {
    float t = u_time;
    float breathe = 1.0 + u_audio * 0.14;

    // Gentle orbital precession
    p.xz *= rot2(t * 0.22);
    p.xy *= rot2(sin(t * 0.19) * 0.26);

    // 4D stereographic twist -> projects a 4D Clifford torus cross-section into fluid 3D
    float r3 = length(p);
    float w = sin(t * 0.42 + r3 * 1.15) * (0.52 + u_audio * 0.18);
    vec4 q4 = vec4(p, w);
    q4.xw *= rot2(t * 0.34);
    q4.yz *= rot2(t * 0.27);
    float proj = 1.85 / max(2.65 - q4.w, 0.95);
    vec3 q = q4.xyz * proj;

    // Primary smooth liquid-glass Clifford torus shell
    float R = 1.02 * breathe;
    float r = 0.24 + 0.05 * sin(t * 0.9 + atan(q.y, q.x) * 3.0);
    vec2 tq = vec2(length(q.xz) - R, q.y);
    float torus1 = length(tq) - r;

    // Orthogonal braided Mobius-like ribbon
    vec3 q2 = q;
    q2.xy *= rot2(1.5708 + t * 0.18);
    float ang = atan(q2.z, q2.x);
    q2.yz *= rot2(ang * 0.5 + t * 0.4);
    vec2 tq2 = vec2(length(q2.xz) - R * 0.92, q2.y);
    float torus2 = length(vec2(tq2.x * 1.35, tq2.y * 0.72)) - 0.13;

    // Subtle organic liquid surface ripples (gyroid micro-sculpture)
    float g = (dot(sin(q * 3.8 + t * 0.6), cos(q.yzx * 3.8 - t * 0.4)) / 3.8) * 0.055;
    float shell = smin(torus1, torus2, 0.32) + g;

    if (u_mode == 1) {
        // Fibonacci-like spiraling nodal twist for vertical Shorts
        vec3 sp = q;
        float spA = length(sp.xy) * 2.2 - t * 0.6;
        sp.xy *= rot2(spA * 0.35);
        shell = smin(shell, length(vec2(length(sp.xy) - 0.62 * breathe, sp.z)) - 0.16, 0.28);
    }

    // Inner molten golden singularity core
    float core = length(p) - (0.31 + 0.06 * sin(t * 2.1) + u_audio * 0.11);

    // 8 floating orbital pearl nodes
    float pearls = 1e5;
    for (int i = 0; i < 6; i++) {
        float fi = float(i);
        float oa = fi * 1.0471975 + t * 0.55;
        float ob = fi * 2.1 + t * 0.31;
        vec3 np = vec3(cos(oa) * 1.62, sin(ob) * 0.62, sin(oa) * 1.62) * (0.96 + 0.06 * u_audio);
        pearls = min(pearls, length(p - np) - 0.085);
    }

    float outer = smin(shell, pearls, 0.16);
    if (core < outer) {
        matId = 1.0; // Molten golden core
        return core;
    }
    matId = 0.0; // Iridescent pearl-obsidian 4D manifold
    return outer;
}

vec3 calcNormal(vec3 p) {
    float dummy;
    const vec2 e = vec2(0.0022, -0.0022);
    return normalize(
        e.xyy * mapScene(p + e.xyy, dummy) +
        e.yyx * mapScene(p + e.yyx, dummy) +
        e.yxy * mapScene(p + e.yxy, dummy) +
        e.xxx * mapScene(p + e.xxx, dummy)
    );
}

void main() {
    vec2 uv = (gl_FragCoord.xy - 0.5 * u_res) / max(min(u_res.x, u_res.y), 1.0);
    float aspect = u_res.x / max(u_res.y, 1.0);
    vec3 ro = vec3(0.0, 0.08 * sin(u_time * 0.25), aspect < 1.0 ? 5.25 : 4.15);
    vec3 rd = normalize(vec3(uv, -1.62));

    // Ultra-chic obsidian studio backdrop with volumetric aurora depth
    float bgRad = length(uv);
    vec3 bg = mix(vec3(0.025, 0.045, 0.105), vec3(0.004, 0.007, 0.018), smoothstep(0.0, 1.35, bgRad));
    bg += vec3(0.06, 0.02, 0.12) * exp(-bgRad * 2.2) * (0.7 + 0.5 * u_audio);
    // Subtle drifting light dust bokeh
    vec2 pbg = uv * 6.0;
    bg += vec3(0.18, 0.45, 0.72) * 0.025 * pow(max(0.0, sin(pbg.x * 1.9 + u_time * 0.4) * cos(pbg.y * 1.7 - u_time * 0.3)), 12.0);

    vec3 col = bg;
    vec3 glowAcc = vec3(0.0);
    float tRay = 0.0;
    float hitMat = 0.0;
    bool hit = false;

    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * tRay;
        if (length(p) > 6.4 && tRay > 2.0) break;
        float d = mapScene(p, hitMat);
        // Volumetric halo emission around the manifold & golden core
        float gFactor = 0.012 / (0.045 + abs(d) * 1.65);
        vec3 gTint = hitMat > 0.5 ? vec3(1.0, 0.76, 0.24) : iridescent(tRay * 0.18 + u_time * 0.08 + length(p) * 0.25 + u_hue);
        glowAcc += gTint * gFactor * (0.024 + 0.018 * u_audio);
        if (d < 0.0028) {
            hit = true;
            break;
        }
        tRay += max(d * 0.68, 0.008);
    }

    if (hit) {
        vec3 p = ro + rd * tRay;
        vec3 n = calcNormal(p);
        vec3 v = -rd;
        float ndv = clamp(dot(n, v), 0.0, 1.0);
        float fres = pow(1.0 - ndv, 3.2);

        vec3 l1 = normalize(vec3(0.7, 0.85, 0.6));
        vec3 l2 = normalize(vec3(-0.85, -0.35, 0.55));
        float diff1 = max(dot(n, l1), 0.0);
        float diff2 = max(dot(n, l2), 0.0);
        float spec1 = pow(max(dot(reflect(-l1, n), v), 0.0), 48.0);
        float spec2 = pow(max(dot(reflect(-l2, n), v), 0.0), 24.0);

        if (hitMat > 0.5) {
            // Molten liquid gold interior core reacting to speech
            vec3 coreBase = mix(vec3(1.0, 0.52, 0.08), vec3(1.0, 0.92, 0.55), pow(ndv, 1.5)) * (1.55 + 1.1 * u_audio);
            col = coreBase * (0.45 + 0.85 * diff1) + vec3(1.0, 0.96, 0.78) * (spec1 * 1.8 + fres * 0.95);
        } else {
            // Obsidian glass + thin-film pearlescent iridescence
            float phase = ndv * 1.45 + length(p) * 0.35 + u_time * 0.11 + u_audio * 0.15;
            vec3 film = iridescent(phase + u_hue);
            vec3 baseObs = vec3(0.025, 0.032, 0.065);
            vec3 rimCol = iridescent(phase + 0.28 + u_hue);
            col = mix(baseObs, film * 0.65, 0.28 + 0.55 * fres);
            col += film * (diff1 * 0.42 + diff2 * 0.22);
            col += rimCol * (fres * (1.45 + 0.45 * u_audio));
            col += vec3(0.95, 0.98, 1.0) * spec1 * 1.65;
            col += vec3(0.75, 0.55, 1.0) * spec2 * 0.75;
        }
        // Soft atmospheric depth blend
        col = mix(col, bg, 1.0 - exp(-0.045 * tRay * tRay));
    }

    col += glowAcc;

    // Subtle cinema vignette + ACES filmic tone curve + anti-banding dither
    col *= smoothstep(1.95, 0.38, bgRad);
    col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);
    col = pow(clamp(col, 0.0, 1.0), vec3(1.0 / 2.2));
    float dither = fract(sin(dot(gl_FragCoord.xy + fract(u_time), vec2(12.9898, 78.233))) * 43758.5453);
    col += (dither - 0.5) / 255.0;

    fragColor = vec4(col, 1.0);
}
"""


def compute_audio_envelope(wav_fp, total_frames, fps):
    try:
        with wave.open(wav_fp, "rb") as wf:
            ch = wf.getnchannels()
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            samples = samples.reshape(-1, ch).mean(axis=1)
        win = max(1, int(sr / fps))
        env = np.zeros(total_frames, dtype=np.float32)
        for i in range(total_frames):
            s0 = i * win
            s1 = min(len(samples), s0 + win)
            if s1 > s0:
                env[i] = float(np.sqrt(np.mean(samples[s0:s1] ** 2)))
        peak = float(np.percentile(env, 98)) if env.size else 1.0
        peak = max(peak, 1e-4)
        env = np.clip(env / peak, 0.0, 1.0)
        # Smooth attack/release so visual motion flows like liquid glass
        sm = np.zeros_like(env)
        cur = 0.0
        for i, val in enumerate(env):
            alpha = 0.32 if val > cur else 0.09
            cur = cur + alpha * (val - cur)
            sm[i] = cur
        return sm
    except Exception:
        return np.zeros(total_frames, dtype=np.float32)


def detect_video_codec(ffmpeg):
    t = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=30:d=0.15",
         "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "17", "-b:v", "0", "-f", "null", "-"],
        capture_output=True, text=True, timeout=15,
    )
    if t.returncode == 0:
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-profile:v", "high"], "RTX_NVENC"
    return ["-threads", "6", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-profile:v", "high"], "CPU_x264_veryfast"


def maybe_generate_nanobanana3_thumb(out_png):
    api_key = load_env("GEMINI_API_KEY")
    if not api_key:
        print("  [NANO BANANA 3] No GEMINI_API_KEY in .env -- skipping API thumbnail (shader thumbnail still saved).")
        return False
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        prompt = (
            "Ultra-sleek minimal luxury 4K YouTube hero thumbnail, centered iridescent liquid-obsidian 4D hypercube "
            "sculpture with razor-thin electric cyan (#38bdf8), royal violet (#a855f7), and molten gold (#facc15) "
            "thin-film reflections floating in a deep obsidian black (#02040a) studio void, subtle volumetric light beam, "
            "cinematic glass caustics, NO text, NO letters, NO watermark, clean negative space."
        )
        resp = client.models.generate_content(
            model="gemini-nano-banana-3",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                image_config=types.ImageConfig(aspect_ratio="16:9", image_size="2K"),
            ),
        )
        for cand in (getattr(resp, "candidates", None) or []):
            for part in (getattr(cand.content, "parts", None) or []):
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    raw = inline.data
                    if isinstance(raw, str):
                        raw = base64.b64decode(raw)
                    with open(out_png, "wb") as f:
                        f.write(raw)
                    print(f"  [NANO BANANA 3] Clean 2K 16:9 hero thumbnail saved -> {out_png}")
                    return True
    except Exception as ex:
        print(f"  [NANO BANANA 3 SKIPPED] {str(ex)[:120]}")
    return False


def render_4k_shader_video(width, height, fps, mode, voice_wav, out_mp4, out_thumb=None, max_sec=None, hue_shift=0.0):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg / ffprobe missing.")

    dr = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice_wav],
        capture_output=True, text=True,
    )
    dur = float((dr.stdout or "15").strip())
    if max_sec:
        dur = min(dur, float(max_sec))
    total_frames = max(1, int(round(dur * fps)))

    env = compute_audio_envelope(voice_wav, total_frames, fps)
    v_codec, enc_name = detect_video_codec(ffmpeg)

    print(f"  [GPU SHADER] Rendering {os.path.basename(out_mp4)} | {width}x{height}@{fps}fps | {total_frames} frames ({dur:.1f}s) | Enc={enc_name}")
    ctx = moderngl.create_standalone_context()
    prog = ctx.program(vertex_shader=VERT_SHADER, fragment_shader=FRAG_SHADER)
    quad = np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, 1.0, 1.0], dtype="f4")
    vbo = ctx.buffer(quad.tobytes())
    vao = ctx.simple_vertex_array(prog, vbo, "in_pos")
    tex = ctx.texture((width, height), 3)
    fbo = ctx.framebuffer(color_attachments=[tex])

    if "u_res" in prog:
        prog["u_res"].value = (float(width), float(height))
    if "u_mode" in prog:
        prog["u_mode"].value = int(mode)
    if "u_hue" in prog:
        prog["u_hue"].value = float(hue_shift)

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-i", voice_wav,
        "-vf", "vflip,format=yuv420p",
        "-map", "0:v", "-map", "1:a",
        *v_codec,
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    mid_idx = total_frames // 2

    try:
        for fi in range(total_frames):
            fbo.use()
            ctx.viewport = (0, 0, width, height)
            prog["u_time"].value = fi / float(fps)
            if "u_audio" in prog:
                prog["u_audio"].value = float(env[fi])
            vao.render(moderngl.TRIANGLE_STRIP)
            raw = fbo.read(components=3, alignment=1)
            proc.stdin.write(raw)

            if out_thumb and fi == mid_idx:
                im = Image.frombytes("RGB", (width, height), raw).transpose(Image.FLIP_TOP_BOTTOM)
                im.resize((1920, 1080), Image.Resampling.LANCZOS).save(out_thumb, "JPEG", quality=94, subsampling=0)

            if fi > 0 and fi % max(1, fps * 4) == 0:
                el = time.time() - t0
                pct = 100.0 * fi / total_frames
                print(f"     {pct:5.1f}% ({fi}/{total_frames} frames) | elapsed {el:.1f}s | {fi/max(el,0.01):.1f} fps render")
        proc.stdin.close()
        proc.wait()
    finally:
        fbo.release()
        tex.release()
        vbo.release()
        prog.release()
        ctx.release()
        gc.collect()

    mb = os.path.getsize(out_mp4) / 1048576.0 if os.path.exists(out_mp4) else 0.0
    print(f"  [COMPLETE] {out_mp4} ({mb:.1f} MB in {time.time()-t0:.1f}s)")


def main():
    accent = "ie"
    fps = 30
    for i, a in enumerate(sys.argv):
        if a == "--accent" and i + 1 < len(sys.argv) and sys.argv[i + 1] in ("ie", "za"):
            accent = sys.argv[i + 1]
        if a == "--fps" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            fps = int(sys.argv[i + 1])

    print("\n[1/4] GENERATING SIDE-BY-SIDE WARM FEMALE VOCAL AUDITIONS (IRISH & SOUTH AFRICAN)")
    aud_txt = (
        "Welcome back... take a quiet breath and notice how smooth this feels. "
        "When the light folds across four dimensions, your mind settles right into the rhythm. "
        "Tell me which accent you want to lead the channel... Irish warmth, or South African velvet."
    )
    synthesize_master_voice(aud_txt, accent="ie",
                            out_wav=os.path.join(TMP_DIR, "aud_ie.wav"),
                            out_mp3=os.path.join(OUT_DIR, "voice_audition_IRISH_Emily.mp3"))
    synthesize_master_voice(aud_txt, accent="za",
                            out_wav=os.path.join(TMP_DIR, "aud_za.wav"),
                            out_mp3=os.path.join(OUT_DIR, "voice_audition_SOUTH_AFRICAN_Leah.mp3"))

    print(f"\n[2/4] MASTERING FLAGSHIP 4K VOICE TRACKS (Active Accent: {accent.upper()})")
    long_wav = os.path.join(TMP_DIR, f"flagship_long_{accent}.wav")
    short_wav = os.path.join(TMP_DIR, f"flagship_short_{accent}.wav")
    synthesize_master_voice(FLAGSHIP_SCRIPT_LONG, accent=accent, out_wav=long_wav, out_mp3=os.path.join(OUT_DIR, f"flagship_long_audio_{accent}.mp3"))
    synthesize_master_voice(FLAGSHIP_SCRIPT_SHORT, accent=accent, out_wav=short_wav, out_mp3=os.path.join(OUT_DIR, f"flagship_short_audio_{accent}.mp3"))

    print("\n[3/4] RENDERING NATIVE 4K 3D-TO-4D IRIDESCENT LIVE MOTION (GPU GLSL SHADER)")
    long_mp4 = os.path.join(OUT_DIR, f"Oracle_4K_4D_Iridescent_Flagship_{accent.upper()}.mp4")
    short_mp4 = os.path.join(OUT_DIR, f"Oracle_4K_4D_Vertical_Short_{accent.upper()}.mp4")
    shader_thumb = os.path.join(OUT_DIR, "Oracle_4K_4D_Shader_THUMB_1920x1080.jpg")
    nb3_thumb = os.path.join(OUT_DIR, "Oracle_NanoBanana3_Hero_THUMB.png")

    render_4k_shader_video(3840, 2160, fps, mode=0, voice_wav=long_wav, out_mp4=long_mp4, out_thumb=shader_thumb)
    render_4k_shader_video(2160, 3840, fps, mode=1, voice_wav=short_wav, out_mp4=short_mp4)

    print("\n[4/4] GENERATING CLEAN NANO BANANA 3 HERO THUMBNAIL (ZERO DOUBLE TEXT)")
    maybe_generate_nanobanana3_thumb(nb3_thumb)

    print("\n" + "=" * 78)
    print(f" [STUDIO V1 READY] Output Folder: {OUT_DIR}")
    print("  1. voice_audition_IRISH_Emily.mp3          (Listen & compare Irish warmth)")
    print("  2. voice_audition_SOUTH_AFRICAN_Leah.mp3   (Listen & compare South African velvet)")
    print(f"  3. {os.path.basename(long_mp4)}  (Native 3840x2160 4K 16:9 Master)")
    print(f"  4. {os.path.basename(short_mp4)} (Native 2160x3840 4K 9:16 Short)")
    print("  Switch accent anytime:  python modules\\nanobanana_4d_shader_engine.py --accent za --fps 60")
    print("=" * 78)


if __name__ == "__main__":
    main()

