import argparse
import os
import shutil
import subprocess
import sys
import wave
import numpy as np

for pkg in ("moderngl", "numpy", "PIL"):
    try:
        __import__(pkg)
    except ImportError:
        pip_name = "pillow" if pkg == "PIL" else pkg
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pip_name])

import moderngl  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "deliverables")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)

VERT_SHADER = """
#version 330
in vec2 in_vert;
void main() {
    gl_Position = vec4(in_vert, 0.0, 1.0);
}
"""

FRAG_SHADER = """
#version 330
uniform vec2 u_res;
uniform float u_time;
uniform float u_seed;
out vec4 fragColor;

mat2 rot(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

float sdOcta(vec3 p, float s) {
    p = abs(p);
    return (p.x + p.y + p.z - s) * 0.57735027;
}

float sdBoxFrame(vec3 p, vec3 b, float e) {
    p = abs(p) - b;
    vec3 q = abs(p + e) - e;
    return min(min(
        length(max(vec3(p.x, q.y, q.z), 0.0)) + min(max(p.x, max(q.y, q.z)), 0.0),
        length(max(vec3(q.x, p.y, q.z), 0.0)) + min(max(q.x, max(p.y, q.z)), 0.0)),
        length(max(vec3(q.x, q.y, p.z), 0.0)) + min(max(q.x, max(q.y, p.z)), 0.0));
}

vec3 palette(float t) {
    vec3 a = vec3(0.08, 0.12, 0.24);
    vec3 b = vec3(0.32, 0.42, 0.52);
    vec3 c = vec3(1.0, 0.9, 0.8);
    vec3 d = vec3(0.00 + u_seed * 0.11, 0.18 + u_seed * 0.07, 0.45);
    return a + b * cos(6.28318 * (c * t + d));
}

void main() {
    vec2 uv = (gl_FragCoord.xy - 0.5 * u_res.xy) / u_res.y;
    float t = u_time;
    vec3 ro = vec3(0.0, 0.0, -3.4 + 0.35 * sin(t * 0.4 + u_seed));
    vec3 rd = normalize(vec3(uv, 1.35));
    vec3 col = vec3(0.015, 0.022, 0.05);

    vec2 p2 = uv;
    float neb = 0.0;
    for (int i = 1; i <= 5; i++) {
        float fi = float(i);
        p2 *= rot(0.28 + 0.04 * t + u_seed * 0.15);
        p2 += vec2(sin(p2.y * fi * 1.7 + t * 0.35), cos(p2.x * fi * 1.5 - t * 0.28)) * 0.18;
        neb += exp(-3.5 * abs(length(p2) - 0.45)) / fi;
    }
    col += palette(neb * 0.45 + t * 0.05) * neb * 0.45;

    float dist = 0.0;
    vec3 glow = vec3(0.0);
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        p.xz *= rot(t * 0.32 + u_seed);
        p.xy *= rot(t * 0.21);
        p.yz *= rot(sin(t * 0.25) * 0.5);

        float w = 0.45 * sin(t * 0.6 + length(p) * 1.4 + u_seed);
        vec3 q = p / (1.0 + 0.22 * w);

        float dOuter = sdBoxFrame(q, vec3(0.95), 0.028);
        vec3 qi = q;
        qi.xz *= rot(-t * 0.65);
        qi.yz *= rot(t * 0.48);
        float dInner = sdBoxFrame(qi, vec3(0.52), 0.022);
        float dCore = sdOcta(qi, 0.26 + 0.04 * sin(t * 2.2));
        float ring = abs(length(vec2(length(p.xz) - 1.35, p.y)) - 0.012);

        float d = min(min(dOuter, dInner), min(dCore, ring));

        glow += vec3(0.18, 0.72, 1.0) * (0.0045 / (0.012 + abs(dOuter) * 1.8));
        glow += vec3(0.15, 0.95, 0.68) * (0.0040 / (0.010 + abs(dInner) * 1.8));
        glow += vec3(1.0, 0.78, 0.32) * (0.0055 / (0.015 + abs(dCore) * 2.2));
        glow += vec3(0.55, 0.35, 1.0) * (0.0020 / (0.015 + ring * 2.5));

        dist += max(0.025, d * 0.65);
        if (dist > 8.0) break;
    }

    col += glow * 0.28;
    col = 1.0 - exp(-col * 1.35);
    float vig = 1.0 - 0.42 * dot(uv, uv);
    col *= clamp(vig, 0.2, 1.0);
    fragColor = vec4(pow(max(col, 0.0), vec3(0.92)), 1.0);
}
"""


def build_layered_432_pad(wav_fp, duration_sec=15, base_hz=432.0, sr=48000):
    n = int(duration_sec * sr)
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float64)
    env = np.minimum(1.0, t / 1.5) * np.minimum(1.0, (duration_sec - t) / 1.5)
    swell = 0.65 + 0.35 * np.sin(2 * np.pi * 0.12 * t)
    left = (
        0.28 * np.sin(2 * np.pi * (base_hz * 0.25) * t)
        + 0.24 * np.sin(2 * np.pi * (base_hz * 0.5) * t)
        + 0.20 * np.sin(2 * np.pi * base_hz * t)
        + 0.12 * np.sin(2 * np.pi * (base_hz * 1.5) * t) * swell
        + 0.06 * np.sin(2 * np.pi * (base_hz * 2.0) * t + np.sin(t))
    ) * env
    right = (
        0.28 * np.sin(2 * np.pi * (base_hz * 0.25) * t + 0.4)
        + 0.24 * np.sin(2 * np.pi * (base_hz * 0.5) * t + 0.2)
        + 0.20 * np.sin(2 * np.pi * (base_hz + 4.0) * t)
        + 0.12 * np.sin(2 * np.pi * (base_hz * 1.5 + 4.0) * t) * swell
        + 0.06 * np.sin(2 * np.pi * (base_hz * 2.0 + 4.0) * t + np.cos(t))
    ) * env
    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 24000, -32767, 32767).astype("<i2")
    with wave.open(wav_fp, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def detect_encoder(ffmpeg):
    test = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.2",
         "-c:v", "h264_nvenc", "-preset", "fast", "-pix_fmt", "yuv420p", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    if test.returncode == 0:
        return "h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "fast", "-b:v", "18M", "-maxrate", "24M", "-bufsize", "36M", "-pix_fmt", "yuv420p", "-profile:v", "high"]
    return "libx264", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high"]


def verify_mp4(mp4_fp):
    ffprobe = shutil.which("ffprobe")
    if not os.path.exists(mp4_fp) or os.path.getsize(mp4_fp) < 200_000:
        return False, "File missing or too small"
    if not ffprobe:
        return True, "Size OK (ffprobe not in PATH)"
    r = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "stream=codec_name,width,height:format=duration",
         "-of", "default=noprint_wrappers=1", mp4_fp],
        capture_output=True, text=True,
    )
    ok = (r.returncode == 0 and "h264" in r.stdout and "aac" in r.stdout)
    return ok, r.stdout.strip().replace("\n", " | ") if ok else r.stderr.strip()[:160]


def render_gpu_4k(out_mp4, duration_sec=15, width=3840, height=2160, fps=24, seed=0.0, thumb_out=None):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("[ABORT] ffmpeg not found in PATH.")
        sys.exit(1)

    enc_name, enc_args = detect_encoder(ffmpeg)
    tmp_mp4 = out_mp4 + ".tmp.mp4"
    wav_fp = out_mp4 + ".wav"

    print(f"[RENDER 4K] Target={os.path.basename(out_mp4)} | {width}x{height}@{fps}fps | {duration_sec}s | Encoder={enc_name}")
    build_layered_432_pad(wav_fp, duration_sec=duration_sec, base_hz=432.0 + seed * 4.0)

    ctx = moderngl.create_standalone_context()
    prog = ctx.program(vertex_shader=VERT_SHADER, fragment_shader=FRAG_SHADER)
    vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4").tobytes())
    vao = ctx.simple_vertex_array(prog, vbo, "in_vert")
    fbo = ctx.simple_framebuffer((width, height))
    fbo.use()
    prog["u_res"].value = (float(width), float(height))
    prog["u_seed"].value = float(seed)

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-i", wav_fp,
        *enc_args,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        tmp_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    total_frames = int(duration_sec * fps)
    thumb_frame_idx = total_frames // 3

    try:
        for i in range(total_frames):
            prog["u_time"].value = i / float(fps)
            ctx.clear(0.0, 0.0, 0.0)
            vao.render(moderngl.TRIANGLE_STRIP)
            raw = fbo.read(components=3, alignment=1)
            arr = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))
            arr = np.flipud(arr)
            if thumb_out and i == thumb_frame_idx:
                Image.fromarray(arr).resize((1280, 720), Image.Resampling.LANCZOS).save(thumb_out)
            proc.stdin.write(arr.tobytes())
            if i % (fps * 3) == 0:
                print(f"  [4K SHADER] {int((i / total_frames) * 100)}% ({i}/{total_frames} frames)")
    finally:
        if proc.stdin:
            proc.stdin.close()
        err_txt = proc.stderr.read().decode("utf-8", errors="replace").strip() if proc.stderr else ""
        rc = proc.wait()
        fbo.release()
        vao.release()
        vbo.release()
        prog.release()
        ctx.release()
        if os.path.exists(wav_fp):
            os.remove(wav_fp)

    if rc != 0:
        print(f"[FAIL] ffmpeg rc={rc}: {err_txt[:220]}")
        if os.path.exists(tmp_mp4):
            os.remove(tmp_mp4)
        sys.exit(1)

    ok, info = verify_mp4(tmp_mp4)
    if not ok:
        print(f"[FAIL] MP4 failed ffprobe validation: {info}")
        if os.path.exists(tmp_mp4):
            os.remove(tmp_mp4)
        sys.exit(1)

    shutil.move(tmp_mp4, out_mp4)
    mb = round(os.path.getsize(out_mp4) / 1048576, 1)
    print(f"[PASS] Verified 4K MP4 -> {out_mp4} ({mb} MB) | {info}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 15-second verified 4K preview")
    ap.add_argument("--batch-vault", action="store_true", help="Re-render Weeks 06-14 into Content_Vault_52Weeks")
    ap.add_argument("--duration", type=int, default=60, help="Duration in seconds for vault episodes (default 60s)")
    args = ap.parse_args()

    if args.batch_vault:
        for idx, wk in enumerate(range(6, 15)):
            mp4 = os.path.join(VAULT_DIR, f"Week_{wk:02d}_Sovereign_Alignment.mp4")
            th = os.path.join(THUMB_DIR, f"Week_{wk:02d}_Sovereign_Alignment_THUMB.png")
            render_gpu_4k(mp4, duration_sec=args.duration, seed=float(idx), thumb_out=th)
    else:
        out_fp = os.path.join(OUT_DIR, "Cinematic_4K_Preview_v2.mp4")
        render_gpu_4k(out_fp, duration_sec=15, seed=0.0)


if __name__ == "__main__":
    main()
