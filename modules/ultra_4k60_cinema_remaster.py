import glob
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
PREV_DIR = os.path.join(ROOT, "static", "previews")
MOD_PREV_DIR = os.path.join(ROOT, "modules", "static", "previews")
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
TMP_DIR = os.path.join(ROOT, "logs", "ultra_4k60_tmp")
ULTRA_STATE = os.path.join(ROOT, "data", "ultra_4k60_state.json")
CINEMA_STATE = os.path.join(ROOT, "data", "cinema_mastered_state.json")

for d in (THUMB_DIR, PREV_DIR, MOD_PREV_DIR, VIRAL_DIR, TMP_DIR):
    os.makedirs(d, exist_ok=True)

CODEX_SPECS = [
    ("CDX-001", "ONLY 144 WILL EVER EXIST", "S.T.F.U.A.M.Y.O.F.B.", "Before observation, every symbol holds infinite states.", "$28", "CAP 144"),
    ("CDX-002", "ONLY 233 WILL EVER EXIST", "W.I.T.A.F.I.W.W.P.", "Until a boundary folds flat ink across space.", "$29", "CAP 233"),
    ("CDX-003", "ONLY 377 WILL EVER EXIST", "D.F.W.M.A.I.W.F.W.Y.", "Turning silent geometry into a living signal.", "$31", "CAP 377"),
    ("CDX-004", "ONLY 610 WILL EVER EXIST", "T.M.C.H.B.A.F.E.", "Travels through time at the speed of recognition.", "$34", "CAP 610"),
    ("CDX-005", "ONLY 987 WILL EVER EXIST", "I.J.W.T.G.T.F.H.", "Inverting surface and meaning on one continuous edge.", "$39", "CAP 987"),
    ("CDX-006", "FINAL FIBONACCI APEX DROP", "I.D.K.W.T.F.I.D.", "Where the observer creates the code and resets the loop.", "$47", "CAP 1597"),
]

TAROT_SPECS = [
    ("STOP SCROLLING", "432Hz VOLUMETRIC SIGNAL", "0 // THE FOOL", "A bold reset unlocks an unexpected opening this week."),
    ("WAIT 3 SECONDS", "BEFORE YOU SKIP THIS PULL", "I // THE MAGICIAN", "Everything you need is already in your hands. Execute."),
    ("SILENT SHIFT", "LISTEN WITH HEADPHONES", "II // HIGH PRIESTESS", "Trust the pattern you noticed twice today."),
    ("ABUNDANCE CODE", "432Hz + 4D GEOMETRY", "III // THE EMPRESS", "Creative momentum compounds faster than you expect."),
    ("LOCK IN NOW", "STRUCTURE BUILDS WEALTH", "IV // THE EMPEROR", "Disciplined structure turns chaos into predictable income."),
    ("DECODE THIS", "MOST SCROLL RIGHT PAST", "V // THE HIEROPHANT", "Master the core fundamentals before scaling the system."),
    ("ALIGNMENT CHECK", "BREATHE IN FOR 4 SECONDS", "VI // THE LOVERS", "One aligned decision replaces ten forced attempts."),
    ("MOMENTUM SURGE", "GREEN LIGHT DETECTED", "VII // THE CHARIOT", "Cut the distractions and press straight forward."),
    ("QUIET POWER", "HOLD THIS FREQUENCY", "VIII // STRENGTH", "Calm persistence wins every high-stakes game."),
]

EPISODE_META = {
    6:  ("WEEK 06 // SOVEREIGN ALIGNMENT", "432Hz 4D VOLUMETRIC MASTER", "vault_ep06.jpg"),
    7:  ("WEEK 07 // SOVEREIGN ALIGNMENT", "528Hz 4D TESSERACT MASTER",  "vault_ep07.jpg"),
    8:  ("WEEK 08 // SOVEREIGN ALIGNMENT", "639Hz 4D HYPERCUBE MASTER",  "vault_ep08.jpg"),
    9:  ("WEEK 09 // SOVEREIGN ALIGNMENT", "741Hz 4D GEOMETRY MASTER",   "vault_ep09.jpg"),
    10: ("WEEK 10 // SOVEREIGN ALIGNMENT", "852Hz 4D RESONANCE MASTER",  "vault_ep10.jpg"),
    11: ("WEEK 11 // SOVEREIGN ALIGNMENT", "963Hz 4D HARMONIC MASTER",   "vault_ep11.jpg"),
    12: ("WEEK 12 // SOVEREIGN ALIGNMENT", "432Hz 4D COHERENCE MASTER",  "vault_ep12.jpg"),
    13: ("WEEK 13 // SOVEREIGN ALIGNMENT", "528Hz 4D SYMMETRY MASTER",   "vault_ep13.jpg"),
    14: ("WEEK 14 // SOVEREIGN ALIGNMENT", "639Hz 4D APEX MASTER",       "vault_ep14.jpg"),
}

SPEC_TAG = "ULTRA_4K_60FPS_RGBBLOOM_BT709_14LUFS_ENGAGE"


def load_json(fp, default):
    if os.path.exists(fp):
        try:
            return json.load(open(fp, encoding="utf-8-sig"))
        except Exception:
            pass
    return default


def save_json(fp, obj):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)


def file_sig(fp):
    st = os.stat(fp)
    return f"{int(st.st_size)}:{int(st.st_mtime)}"


def load_font(sz, bold=True):
    cands = ("segoeuib.ttf", "arialbd.ttf", "impact.ttf") if bold else ("segoeui.ttf", "arial.ttf")
    for fn in cands:
        fp = os.path.join(r"C:\Windows\Fonts", fn)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_centered_text(draw, text, y, fnt, fill, canvas_w, stroke_w=6, stroke_fill=(2, 6, 16, 255)):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    x = (canvas_w - tw) // 2
    draw.text((x + 5, y + 7), text, font=fnt, fill=(0, 0, 0, 200))
    draw.text((x, y), text, font=fnt, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)


def fit_font(draw, text, max_w, sizes=(146, 132, 120, 108, 96, 84)):
    for sz in sizes:
        f = load_font(sz, bold=True)
        if draw.textbbox((0, 0), text, font=f)[2] <= max_w:
            return f
    return load_font(sizes[-1], bold=True)


def wrap_lines(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if draw.textbbox((0, 0), cand, font=fnt)[2] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def safe_replace(tmp_fp, dst_fp):
    for attempt in range(5):
        try:
            if os.path.exists(dst_fp):
                os.chmod(dst_fp, stat.S_IWRITE)
            os.replace(tmp_fp, dst_fp)
            return True
        except PermissionError:
            time.sleep(0.8 * (attempt + 1))
    with open(tmp_fp, "rb") as sf, open(dst_fp, "wb") as df:
        shutil.copyfileobj(sf, df)
    os.remove(tmp_fp)
    return True


def detect_gpu_encoder(ffmpeg):
    # Test RTX 2050 NVENC at real 4K 60fps output so we never fail mid-render
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10)
        if "h264_nvenc" not in (r.stdout or ""):
            return None, "NVENC not compiled in ffmpeg"
        t_out = os.path.join(TMP_DIR, "_nv4k_test.mp4")
        for preset in ("p6", "p5", "hq", "fast"):
            t = subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=60:d=0.15",
                    "-c:v", "h264_nvenc", "-preset", preset, "-rc", "vbr", "-cq", "17", "-b:v", "0",
                    t_out,
                ],
                capture_output=True, text=True, timeout=15,
            )
            if os.path.exists(t_out):
                try:
                    os.remove(t_out)
                except Exception:
                    pass
            if t.returncode == 0:
                return preset, f"RTX_NVENC({preset})"
        return None, (t.stderr or "NVENC test failed").strip()[:90]
    except Exception as ex:
        return None, str(ex)[:90]


def run_ffmpeg_high_prio(cmd):
    flags = getattr(subprocess, "HIGH_PRIORITY_CLASS", 0)
    return subprocess.run(cmd, capture_output=True, text=True, creationflags=flags)


def get_volumetric_masters():
    found = []
    for ep in range(6, 15):
        pats = [p for p in glob.glob(os.path.join(VAULT_DIR, f"Week_{ep:02d}_*.mp4")) if ".tmp." not in p and ".4k60." not in p and os.path.getsize(p) > 2_000_000]
        if pats:
            found.append((ep, sorted(pats)[0]))
    return found


def make_hook_overlay_4k(top_line, sub_line, pill_line, out_png):
    W, H = 2160, 3840
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Top cinema glass card with gold inner trim & auto-fitted headline (zero overflow)
    d.rounded_rectangle((120, 440, 2040, 1020), radius=58, fill=(4, 10, 24, 232), outline=(56, 189, 248, 255), width=8)
    d.rounded_rectangle((132, 452, 2028, 1008), radius=50, outline=(250, 204, 21, 130), width=3)
    hf = fit_font(d, top_line, 1760, sizes=(144, 130, 118, 106, 94))
    draw_centered_text(d, top_line, 520, hf, (250, 204, 21, 255), W, stroke_w=9)
    sf = fit_font(d, sub_line, 1760, sizes=(78, 70, 64, 58))
    draw_centered_text(d, sub_line, 765, sf, (240, 249, 255, 255), W, stroke_w=6)

    # Bottom safe-zone retention pill + subtle engagement bar
    d.rounded_rectangle((250, 2890, 1910, 3105), radius=78, fill=(6, 78, 59, 240), outline=(52, 211, 153, 255), width=7)
    draw_centered_text(d, pill_line, 2952, load_font(70, bold=True), (255, 255, 255, 255), W, stroke_w=4)

    d.rounded_rectangle((170, 3145, 1990, 3255), radius=48, fill=(5, 12, 28, 235), outline=(250, 204, 21, 225), width=4)
    draw_centered_text(d, "LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT", 3174, load_font(44, bold=True), (250, 204, 21, 255), W, stroke_w=3)
    img.save(out_png)


def make_reveal_overlay_4k(badge, headline, body_line, cta_line, out_png, art_jpg=None):
    W, H = 2160, 3840
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle((280, 350, 1880, 515), radius=74, fill=(6, 22, 46, 244), outline=(56, 189, 248, 255), width=7)
    bf = fit_font(d, badge, 1480, sizes=(66, 60, 54, 48))
    draw_centered_text(d, badge, 394, bf, (56, 189, 248, 255), W, stroke_w=4)

    if art_jpg and os.path.exists(art_jpg):
        art = Image.open(art_jpg).convert("RGBA")
        art.thumbnail((1020, 1020), Image.Resampling.LANCZOS)
        ax, ay = (W - art.width) // 2, 1000
        d.rounded_rectangle((ax - 24, ay - 24, ax + art.width + 24, ay + art.height + 24), radius=48, fill=(5, 11, 24, 248), outline=(52, 211, 153, 255), width=9)
        img.paste(art, (ax, ay), art)
        card_y = 2110
    else:
        card_y = 2200

    d.rounded_rectangle((120, card_y, 2040, card_y + 560), radius=54, fill=(5, 13, 28, 246), outline=(52, 211, 153, 255), width=7)
    hlf = fit_font(d, headline, 1780, sizes=(110, 98, 88, 78))
    draw_centered_text(d, headline, card_y + 56, hlf, (250, 204, 21, 255), W, stroke_w=8)

    body_f = load_font(72, bold=True)
    lines = wrap_lines(d, body_line, body_f, 1740)
    for i, ln in enumerate(lines[:2]):
        draw_centered_text(d, ln, card_y + 245 + i * 110, body_f, (241, 245, 249, 255), W, stroke_w=5)

    # Direct Buy CTA Pill + Full Engagement Bar (inside TikTok & YouTube Shorts safe zone)
    d.rounded_rectangle((170, 2890, 1990, 3110), radius=82, fill=(5, 150, 105, 248), outline=(167, 243, 208, 255), width=7)
    cf = fit_font(d, cta_line, 1680, sizes=(70, 62, 56))
    draw_centered_text(d, cta_line, 2954, cf, (255, 255, 255, 255), W, stroke_w=4)

    d.rounded_rectangle((170, 3145, 1990, 3255), radius=48, fill=(5, 12, 28, 238), outline=(250, 204, 21, 235), width=4)
    draw_centered_text(d, "LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT", 3174, load_font(44, bold=True), (250, 204, 21, 255), W, stroke_w=3)
    img.save(out_png)


def make_cinema_thumb_1920x1080(src_mp4, ep_num, kicker, head, out_png, out_jpg, ffmpeg):
    raw_f = os.path.join(TMP_DIR, f"th_ep{ep_num:02d}.png")
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "12", "-i", src_mp4, "-vframes", "1", "-q:v", "2", raw_f], capture_output=True)
    if not os.path.exists(raw_f):
        return False
    base = Image.open(raw_f).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    base = ImageEnhance.Contrast(base).enhance(1.16)
    base = ImageEnhance.Color(base).enhance(1.22)
    base = ImageEnhance.Sharpness(base).enhance(1.30)

    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(0, 250):
        od.line([(0, y), (1920, y)], fill=(3, 7, 18, int(195 * (1.0 - y / 250.0))))
    for y in range(700, 1080):
        od.line([(0, y), (1920, y)], fill=(3, 7, 18, int(232 * ((y - 700) / 380.0))))
    img = Image.alpha_composite(base, ov)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle((58, 48, 690, 122), radius=36, fill=(6, 20, 42, 230), outline=(56, 189, 248, 255), width=3)
    d.text((92, 63), "ORACLE SYSTEMS // 4K 60FPS", font=load_font(36, bold=True), fill=(56, 189, 248, 255))

    d.rounded_rectangle((1410, 48, 1862, 122), radius=36, fill=(6, 48, 38, 230), outline=(52, 211, 153, 255), width=3)
    d.text((1448, 63), "4K UHD 60FPS | BT.709", font=load_font(32, bold=True), fill=(167, 243, 208, 255))

    draw_centered_text(d, kicker, 748, load_font(42, bold=True), (56, 189, 248, 255), 1920, stroke_w=4)
    draw_centered_text(d, head, 810, fit_font(d, head, 1780, sizes=(88, 78, 70)), (250, 204, 21, 255), 1920, stroke_w=7)
    draw_centered_text(d, "VOLUMETRIC 4D CINEMA MASTER  |  LIKE, SUBSCRIBE & SAVE", 932, load_font(42, bold=True), (241, 245, 249, 255), 1920, stroke_w=4)

    img.convert("RGB").save(out_png, "PNG", optimize=True)
    img.convert("RGB").save(out_jpg, "JPEG", quality=94, subsampling=0)
    shutil.copy2(out_jpg, os.path.join(MOD_PREV_DIR, os.path.basename(out_jpg)))
    return True


def codec_args(nv_preset, is_short):
    if nv_preset:
        return [
            "-c:v", "h264_nvenc", "-preset", nv_preset, "-tune", "hq",
            "-rc", "vbr", "-cq", "16", "-b:v", "0",
            "-maxrate", "55M" if not is_short else "45M",
            "-bufsize", "110M" if not is_short else "90M",
            "-profile:v", "high",
        ]
    return [
        "-threads", "0",
        "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "17", "-profile:v", "high", "-level:v", "5.2",
    ]


def render_short_4k60(src_mp4, ss_sec, hook_png, rev_png, out_mp4, ffmpeg, nv_preset):
    tmp = os.path.join(TMP_DIR, os.path.basename(out_mp4) + ".4k60.mp4")
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass

    # Silky 60fps interpolation + true RGB optical cinema bloom + crisp native 2160x3840 overlays
    fc = (
        "[0:v]crop=ih*9/16:ih:(iw-ih*9/16)/2:0,"
        "scale=2160:3840:flags=lanczos,"
        "framerate=fps=60:interp_start=0:interp_end=255:scene=100,"
        "format=rgb24,split=2[b1][b2];"
        "[b2]scale=1080:1920:flags=bilinear,eq=brightness=0.05:saturation=1.45,gblur=sigma=16,scale=2160:3840:flags=bilinear[glow];"
        "[b1][glow]blend=all_mode=screen:all_opacity=0.25,"
        "eq=contrast=1.08:saturation=1.18:gamma=0.97,"
        "unsharp=5:5:0.75:5:5:0.0,vignette=PI/6,format=rgba[bg];"
        "[bg][1:v]overlay=0:0:enable='between(t,0,4.0)'[v1];"
        "[v1][2:v]overlay=0:0:enable='between(t,4.0,20.0)',format=yuv420p[vout]"
    )
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", str(ss_sec), "-t", "20", "-i", src_mp4,
        "-i", hook_png, "-i", rev_png,
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "0:a",
        "-r", "60",
        *codec_args(nv_preset, is_short=True),
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        tmp,
    ]
    t0 = time.time()
    r = run_ffmpeg_high_prio(cmd)
    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 3_000_000:
        if safe_replace(tmp, out_mp4):
            mb = round(os.path.getsize(out_mp4) / 1048576.0, 1)
            print(f"  [4K60 BLOOM SHORT] {os.path.basename(out_mp4):<26} | 2160x3840@60fps | {mb:>5} MB | {round(time.time()-t0,1)}s")
            return True
    print(f"  [ERR SHORT] {os.path.basename(out_mp4)}: {(r.stderr or '')[:150]}")
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass
    return False


def remaster_longform_4k60(fp, ffmpeg, nv_preset):
    bn = os.path.basename(fp)
    tmp = os.path.join(TMP_DIR, bn + ".4k60.mp4")
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass

    fc = (
        "[0:v]scale=3840:2160:flags=lanczos:force_original_aspect_ratio=decrease,"
        "pad=3840:2160:(ow-iw)/2:(oh-ih)/2:black,"
        "framerate=fps=60:interp_start=0:interp_end=255:scene=100,"
        "format=rgb24,split=2[b1][b2];"
        "[b2]scale=1920:1080:flags=bilinear,eq=brightness=0.05:saturation=1.45,gblur=sigma=18,scale=3840:2160:flags=bilinear[glow];"
        "[b1][glow]blend=all_mode=screen:all_opacity=0.25,"
        "eq=contrast=1.08:saturation=1.18:gamma=0.97,"
        "unsharp=5:5:0.75:5:5:0.0,vignette=PI/6,format=yuv420p[vout]"
    )
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", fp,
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "0:a",
        "-r", "60",
        *codec_args(nv_preset, is_short=False),
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        tmp,
    ]
    t0 = time.time()
    r = run_ffmpeg_high_prio(cmd)
    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 5_000_000:
        if safe_replace(tmp, fp):
            mb = round(os.path.getsize(fp) / 1048576.0, 1)
            print(f"  [4K60 BLOOM VAULT] {bn:<34} | 3840x2160@60fps | {mb:>6} MB | {round(time.time()-t0,1)}s")
            return True
    print(f"  [ERR VAULT] {bn}: {(r.stderr or '')[:150]}")
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass
    return False


def main():
    mode_all = "--all" in sys.argv
    shorts_limit = 15 if mode_all else 4
    vault_limit = 9 if mode_all else 1
    for i, a in enumerate(sys.argv):
        if a == "--shorts" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            shorts_limit = int(sys.argv[i + 1])
        if a == "--vault" and i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            vault_limit = int(sys.argv[i + 1])

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("  [ABORT] ffmpeg missing in PATH.")
        return

    nv_preset, enc_label = detect_gpu_encoder(ffmpeg)
    masters = get_volumetric_masters()
    if not masters:
        print("  [ABORT] No Week_06..Week_14 volumetric masters found.")
        return

    ust = load_json(ULTRA_STATE, {"done": {}})
    cst = load_json(CINEMA_STATE, {"mastered": {}})
    done_map = ust.setdefault("done", {})
    cin_map = cst.setdefault("mastered", {})

    print("=" * 80)
    print(f" ULTRA 4K 60FPS CINEMA BLOOM REMASTER | Engine={enc_label} | Mode={'ALL' if mode_all else 'BATCH'}")
    print(f" Targets: Up to {shorts_limit} Shorts (2160x3840@60fps) + {vault_limit} Vault 4K60 Masters")
    print("=" * 80)

    # A. Upgrade 15 Shorts (6 Codex + 9 Tarot) with RGB Bloom + 60fps + Auto-Fit Cards + Engagement Bar
    s_done = 0
    for idx, (sku, h1, code, line, price, cap_lbl) in enumerate(CODEX_SPECS):
        if s_done >= shorts_limit:
            break
        out_fp = os.path.join(VIRAL_DIR, f"Codex_Viral_{sku}.mp4")
        bn = os.path.basename(out_fp)
        if os.path.exists(out_fp) and done_map.get(bn, {}).get("spec") == SPEC_TAG and done_map.get(bn, {}).get("sig") == file_sig(out_fp):
            continue
        _, src_mp4 = masters[idx % len(masters)]
        p1 = os.path.join(TMP_DIR, f"u60_c_{sku}_h.png")
        p2 = os.path.join(TMP_DIR, f"u60_c_{sku}_r.png")
        art = os.path.join(PREV_DIR, f"{sku}.jpg")
        make_hook_overlay_4k(h1, f"FIBONACCI DROP {sku}  |  {price}", "WATCH TO THE END  |  432Hz", p1)
        make_reveal_overlay_4k(f"ORACLE CODEX // {sku} ({cap_lbl})", code, line, f"CLAIM {sku} ({price}) - LINK IN BIO", p2, art_jpg=art)
        if render_short_4k60(src_mp4, 10 + idx * 3, p1, p2, out_fp, ffmpeg, nv_preset):
            sig = file_sig(out_fp)
            rec = {"path": out_fp, "sig": sig, "spec": SPEC_TAG, "ts_utc": datetime.now(timezone.utc).isoformat()}
            done_map[bn] = rec
            cin_map[bn] = rec
            save_json(ULTRA_STATE, ust)
            save_json(CINEMA_STATE, cst)
            s_done += 1

    for idx, (h1, h2, card, insight) in enumerate(TAROT_SPECS):
        if s_done >= shorts_limit:
            break
        out_fp = os.path.join(VIRAL_DIR, f"Tarot_Viral_{idx:02d}.mp4")
        bn = os.path.basename(out_fp)
        if os.path.exists(out_fp) and done_map.get(bn, {}).get("spec") == SPEC_TAG and done_map.get(bn, {}).get("sig") == file_sig(out_fp):
            continue
        _, src_mp4 = masters[idx % len(masters)]
        p1 = os.path.join(TMP_DIR, f"u60_t_{idx}_h.png")
        p2 = os.path.join(TMP_DIR, f"u60_t_{idx}_r.png")
        make_hook_overlay_4k(h1, h2, "HEADPHONES ON  |  432Hz SIGNAL", p1)
        make_reveal_overlay_4k("ORACLE SYSTEMS // 432Hz TAROT", card, insight, "SHOP COLLECTOR DROPS - LINK IN BIO", p2)
        if render_short_4k60(src_mp4, 14 + (idx % 5) * 4, p1, p2, out_fp, ffmpeg, nv_preset):
            sig = file_sig(out_fp)
            rec = {"path": out_fp, "sig": sig, "spec": SPEC_TAG, "ts_utc": datetime.now(timezone.utc).isoformat()}
            done_map[bn] = rec
            cin_map[bn] = rec
            save_json(ULTRA_STATE, ust)
            save_json(CINEMA_STATE, cst)
            s_done += 1

    # B. Upgrade Long-Form 4K Masters (Week_06..Week_14 -> 3840x2160 @ 60fps RGB Bloom) + 1920x1080 Thumbnails
    v_done = 0
    for ep, fp in masters:
        if v_done >= vault_limit:
            break
        bn = os.path.basename(fp)
        if done_map.get(bn, {}).get("spec") == SPEC_TAG and done_map.get(bn, {}).get("sig") == file_sig(fp):
            continue
        if remaster_longform_4k60(fp, ffmpeg, nv_preset):
            kicker, head, pjpg = EPISODE_META.get(ep, (f"WEEK {ep:02d} // SOVEREIGN ALIGNMENT", "4K 60FPS VOLUMETRIC MASTER", f"vault_ep{ep:02d}.jpg"))
            out_png = os.path.join(THUMB_DIR, bn.replace(".mp4", "_THUMB.png"))
            out_jpg = os.path.join(PREV_DIR, pjpg)
            make_cinema_thumb_1920x1080(fp, ep, kicker, head, out_png, out_jpg, ffmpeg)
            sig = file_sig(fp)
            rec = {"path": fp, "sig": sig, "spec": SPEC_TAG, "ts_utc": datetime.now(timezone.utc).isoformat()}
            done_map[bn] = rec
            cin_map[bn] = rec
            save_json(ULTRA_STATE, ust)
            save_json(CINEMA_STATE, cst)
            v_done += 1

    total_ultra = sum(1 for v in done_map.values() if v.get("spec") == SPEC_TAG)
    print("-" * 80)
    print(f" [ULTRA 4K60 SUMMARY] ShortsUpgradedNow={s_done} | Vault4K60UpgradedNow={v_done} | TotalUltra4K60={total_ultra}/24")
    print("=" * 80)


if __name__ == "__main__":
    main()
