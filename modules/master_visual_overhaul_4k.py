import glob
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
THUMB_DIR = os.path.join(VAULT_DIR, "thumbnails")
PREV_DIR = os.path.join(ROOT, "static", "previews")
MOD_PREV_DIR = os.path.join(ROOT, "modules", "static", "previews")
CLEAN_BG_4K = os.path.join(ROOT, "deliverables", "clean_bg_4k_volumetric")
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
TMP_DIR = os.path.join(ROOT, "logs", "master_4k_tmp")
MASTER_STATE = os.path.join(ROOT, "data", "cinema_mastered_state.json")

for d in (THUMB_DIR, PREV_DIR, MOD_PREV_DIR, CLEAN_BG_4K, VIRAL_DIR, TMP_DIR):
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


def load_font(sz, bold=True):
    cands = (
        ("segoeuib.ttf", "arialbd.ttf", "impact.ttf", "calibrib.ttf")
        if bold
        else ("segoeui.ttf", "arial.ttf", "calibri.ttf")
    )
    for fn in cands:
        fp = os.path.join(r"C:\Windows\Fonts", fn)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_centered_text(draw, text, y, fnt, fill, canvas_w, stroke_w=6, stroke_fill=(2, 6, 16, 255), shadow=True):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    x = (canvas_w - tw) // 2
    if shadow:
        draw.text((x + 4, y + 6), text, font=fnt, fill=(0, 0, 0, 190))
    draw.text((x, y), text, font=fnt, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)


def wrap_lines(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        bw = draw.textbbox((0, 0), cand, font=fnt)[2]
        if bw <= max_w or not cur:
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


def detect_nvenc(ffmpeg):
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10)
        if "h264_nvenc" not in (r.stdout or ""):
            return False
        t_out = os.path.join(TMP_DIR, "_nv_check.mp4")
        t = subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.2", "-c:v", "h264_nvenc", "-preset", "p4", t_out],
            capture_output=True, text=True, timeout=15,
        )
        if os.path.exists(t_out):
            os.remove(t_out)
        return t.returncode == 0
    except Exception:
        return False


def get_volumetric_masters():
    """Return ONLY the high-acuity Week_06..Week_14 4K volumetric renders (never legacy Week_01..05)."""
    found = []
    for ep in range(6, 15):
        pats = glob.glob(os.path.join(VAULT_DIR, f"Week_{ep:02d}_*.mp4"))
        pats = [p for p in pats if ".tmp." not in p and ".master." not in p and os.path.getsize(p) > 2_000_000]
        if pats:
            found.append((ep, sorted(pats)[0]))
    return found


def make_cinema_thumbnail_1920x1080(src_mp4, ep_num, top_kicker, main_headline, sub_line, out_png, out_jpg, ffmpeg):
    raw_frame = os.path.join(TMP_DIR, f"frame_ep{ep_num:02d}.png")
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "12", "-i", src_mp4, "-vframes", "1", "-q:v", "2", raw_frame],
        capture_output=True, text=True,
    )
    if not os.path.exists(raw_frame):
        return False

    base = Image.open(raw_frame).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    base = ImageEnhance.Contrast(base).enhance(1.12)
    base = ImageEnhance.Color(base).enhance(1.15)
    base = ImageEnhance.Sharpness(base).enhance(1.25)

    # Luxury top/bottom gradient scrim so typography pops effortlessly on mobile & desktop
    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(0, 260):
        a = int(195 * (1.0 - y / 260.0))
        od.line([(0, y), (1920, y)], fill=(3, 7, 18, a))
    for y in range(720, 1080):
        a = int(225 * ((y - 720) / 360.0))
        od.line([(0, y), (1920, y)], fill=(3, 7, 18, a))
    img = Image.alpha_composite(base, ov)
    d = ImageDraw.Draw(img)

    # Top sleek pill badge
    d.rounded_rectangle((62, 52, 650, 124), radius=36, fill=(6, 20, 42, 225), outline=(56, 189, 248, 255), width=3)
    d.text((96, 67), "ORACLE SYSTEMS // 4K UHD", font=load_font(36, bold=True), fill=(56, 189, 248, 255))

    # Top-right resolution/frequency badge
    d.rounded_rectangle((1460, 52, 1858, 124), radius=36, fill=(6, 48, 38, 225), outline=(52, 211, 153, 255), width=3)
    d.text((1500, 67), "3840x2160  |  BT.709", font=load_font(32, bold=True), fill=(167, 243, 208, 255))

    # Bottom luxury articulated typography
    draw_centered_text(d, top_kicker, 760, load_font(42, bold=True), (56, 189, 248, 255), 1920, stroke_w=4)
    draw_centered_text(d, main_headline, 822, load_font(88, bold=True), (250, 204, 21, 255), 1920, stroke_w=7)
    draw_centered_text(d, sub_line, 938, load_font(44, bold=True), (241, 245, 249, 255), 1920, stroke_w=4)

    img.convert("RGB").save(out_png, "PNG", optimize=True)
    img.convert("RGB").save(out_jpg, "JPEG", quality=93, subsampling=0)
    shutil.copy2(out_jpg, os.path.join(MOD_PREV_DIR, os.path.basename(out_jpg)))
    return True


def make_4k_vertical_hook_png(top_line, sub_line, pill_line, out_png):
    # Native 2160x3840 4K Vertical (2x crispness; respects TikTok/Shorts safe margins)
    W, H = 2160, 3840
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Top glassmorphic card inside safe zone (y=460..1040, left/right 150px margin)
    d.rounded_rectangle((140, 460, 2020, 1020), radius=56, fill=(5, 11, 26, 228), outline=(56, 189, 248, 255), width=8)
    d.rounded_rectangle((148, 468, 2012, 1012), radius=50, outline=(250, 204, 21, 95), width=3)
    hf = load_font(148, bold=True)
    for sz in (148, 134, 122, 110, 98):
        cand = load_font(sz, bold=True)
        if d.textbbox((0, 0), top_line, font=cand)[2] <= 1740:
            hf = cand; break
    draw_centered_text(d, top_line, 545, hf, (250, 204, 21, 255), W, stroke_w=9)
    draw_centered_text(d, sub_line, 760, load_font(78, bold=True), (240, 249, 255, 255), W, stroke_w=6)

    # Bottom safe-zone retention pill (y=2920..3140, safely above Shorts/TikTok caption UI)
    d.rounded_rectangle((280, 2920, 1880, 3130), radius=76, fill=(6, 78, 59, 238), outline=(52, 211, 153, 255), width=7)
    draw_centered_text(d, pill_line, 2978, load_font(72, bold=True), (255, 255, 255, 255), W, stroke_w=4)
    img.save(out_png)


def make_4k_vertical_reveal_png(badge, headline, body_line, cta_line, out_png, art_jpg=None):
    W, H = 2160, 3840
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Top brand badge (safe below status bar)
    d.rounded_rectangle((310, 360, 1850, 520), radius=72, fill=(6, 22, 46, 242), outline=(56, 189, 248, 255), width=7)
    draw_centered_text(d, badge, 400, load_font(68, bold=True), (56, 189, 248, 255), W, stroke_w=4)

    if art_jpg and os.path.exists(art_jpg):
        art = Image.open(art_jpg).convert("RGBA")
        art.thumbnail((1040, 1040), Image.Resampling.LANCZOS)
        ax, ay = (W - art.width) // 2, 1020
        d.rounded_rectangle((ax - 24, ay - 24, ax + art.width + 24, ay + art.height + 24), radius=48, fill=(5, 11, 24, 246), outline=(52, 211, 153, 255), width=9)
        img.paste(art, (ax, ay), art)
        card_y = 2160
    else:
        card_y = 2240

    # Articulated message card (high contrast, generous breathing room, zero clipping)
    d.rounded_rectangle((130, card_y, 2030, card_y + 560), radius=54, fill=(5, 13, 28, 244), outline=(52, 211, 153, 255), width=7)
    draw_centered_text(d, headline, card_y + 56, load_font(112, bold=True), (250, 204, 21, 255), W, stroke_w=8)

    body_font = load_font(74, bold=True)
    lines = wrap_lines(d, body_line, body_font, 1740)
    for i, ln in enumerate(lines[:2]):
        draw_centered_text(d, ln, card_y + 245 + i * 114, body_font, (241, 245, 249, 255), W, stroke_w=5)

    # Bottom CTA pill (safely above YouTube Shorts & TikTok bottom overlay)
    d.rounded_rectangle((170, 2940, 1990, 3165), radius=82, fill=(5, 150, 105, 248), outline=(167, 243, 208, 255), width=7)
    draw_centered_text(d, cta_line, 3006, load_font(72, bold=True), (255, 255, 255, 255), W, stroke_w=4)
    # Full Engagement Reminder Bar (Safely inside Shorts/TikTok bottom margin)
    d.rounded_rectangle((170, 3190, 1990, 3295), radius=48, fill=(5, 12, 28, 232), outline=(250, 204, 21, 220), width=4)
    draw_centered_text(d, "LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT", 3218, load_font(44, bold=True), (250, 204, 21, 255), W, stroke_w=3)
    img.save(out_png)


def file_sig(fp):
    st = os.stat(fp)
    return f"{int(st.st_size)}:{int(st.st_mtime)}"


def render_4k_short_direct(bg_4k_src, ss_offset, hook_png, rev_png, out_mp4, ffmpeg, use_nvenc):
    tmp = os.path.join(TMP_DIR, os.path.basename(out_mp4) + ".4k.mp4")
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass

    if use_nvenc:
        v_codec = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "17", "-b:v", "0", "-maxrate", "42M", "-bufsize", "84M", "-profile:v", "high"]
    else:
        v_codec = ["-c:v", "libx264", "-preset", "fast", "-crf", "17", "-profile:v", "high", "-level:v", "5.2"]

    # Single-pass native 4K crop + cinematic grade + native 2160x3840 overlays + -14 LUFS audio
    fc = (
        "[0:v]crop=ih*9/16:ih:(iw-ih*9/16)/2:0,"
        "scale=2160:3840:flags=lanczos,"
        "eq=contrast=1.07:saturation=1.16:gamma=0.98,"
        "unsharp=5:5:0.6:5:5:0.0,"
        "vignette=PI/6[bg];"
        "[bg][1:v]overlay=0:0:enable='between(t,0,4.0)'[v1];"
        "[v1][2:v]overlay=0:0:enable='between(t,4.0,20.0)',format=yuv420p[vout]"
    )
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", str(ss_offset), "-t", "20", "-i", bg_4k_src,
        "-i", hook_png, "-i", rev_png,
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "0:a",
        *v_codec,
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        tmp,
    ]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 2_000_000:
        ok = safe_replace(tmp, out_mp4)
        if ok:
            mb = round(os.path.getsize(out_mp4) / 1048576.0, 1)
            print(f"  [4K CINEMA SHORT] {os.path.basename(out_mp4):<26} | 2160x3840 BT709 -14LUFS | {mb:>5} MB | {round(time.time()-t0,1)}s")
            return True
    print(f"  [ERR SHORT] {os.path.basename(out_mp4)}: {(r.stderr or '')[:140]}")
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass
    return False


def main():
    subprocess.run(["taskkill", "/F", "/IM", "Microsoft.Media.Player.exe"], capture_output=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("  [ABORT] ffmpeg missing in PATH.")
        return

    use_nvenc = detect_nvenc(ffmpeg)
    masters = get_volumetric_masters()
    if not masters:
        print("  [ABORT] No Week_06..Week_14 4K volumetric masters found in Content_Vault_52Weeks/")
        return

    print("=" * 80)
    print(f" [1/5] REDOING ALL 1920x1080 CINEMA THUMBNAILS (WEEK 06-14 VOLUMETRIC MASTERS)")
    print("=" * 80)
    thumbs_ok = 0
    for ep, mp4_fp in masters:
        kicker, head, prev_jpg = EPISODE_META.get(ep, (f"WEEK {ep:02d} // SOVEREIGN ALIGNMENT", "4K 4D VOLUMETRIC MASTER", f"vault_ep{ep:02d}.jpg"))
        out_png = os.path.join(THUMB_DIR, os.path.basename(mp4_fp).replace(".mp4", "_THUMB.png"))
        out_jpg = os.path.join(PREV_DIR, prev_jpg)
        if make_cinema_thumbnail_1920x1080(mp4_fp, ep, kicker, head, "NATIVE 4K VOLUMETRIC GEOMETRY + HARMONIC AUDIO", out_png, out_jpg, ffmpeg):
            thumbs_ok += 1
            print(f"  [THUMB 1920x1080] Week_{ep:02d} -> {os.path.basename(out_png)} & /previews/{prev_jpg}")

    print("\n" + "=" * 80)
    print(f" [2/5] RENDERING ALL 15 SHORTS AT NATIVE 4K VERTICAL (2160x3840) FROM WEEK 06-14")
    print(f"       Encoder={'RTX_NVENC_HQ' if use_nvenc else 'CPU_H264_CRF17'} | Zero Legacy Week 01-05 | Zero Ghost Text")
    print("=" * 80)

    state = json.load(open(MASTER_STATE, encoding="utf-8-sig")) if os.path.exists(MASTER_STATE) else {"mastered": {}}
    mastered = state.get("mastered") or {}
    ok_c, ok_t = 0, 0

    # Render all 6 Codex Shorts natively in 4K Vertical directly from Week_06..Week_11
    for idx, (sku, h1, code, line, price, cap_lbl) in enumerate(CODEX_SPECS):
        _, src_mp4 = masters[idx % len(masters)]
        p1 = os.path.join(TMP_DIR, f"4k_c_{sku}_h.png")
        p2 = os.path.join(TMP_DIR, f"4k_c_{sku}_r.png")
        art = os.path.join(PREV_DIR, f"{sku}.jpg")
        make_4k_vertical_hook_png(h1, f"FIBONACCI DROP {sku}  |  {price}", "WATCH TO THE END  |  432Hz", p1)
        make_4k_vertical_reveal_png(f"ORACLE CODEX // {sku}  ({cap_lbl})", code, line, f"CLAIM {sku} ({price}) - LINK IN BIO", p2, art_jpg=art)
        out_fp = os.path.join(VIRAL_DIR, f"Codex_Viral_{sku}.mp4")
        if render_4k_short_direct(src_mp4, 10 + idx * 3, p1, p2, out_fp, ffmpeg, use_nvenc):
            ok_c += 1
            mastered[os.path.basename(out_fp)] = {"path": out_fp, "sig": file_sig(out_fp), "mastered_utc": datetime.now(timezone.utc).isoformat(), "spec": "NATIVE_4K_VERTICAL_BT709_14LUFS"}

    # Render all 9 Tarot Shorts natively in 4K Vertical directly from Week_06..Week_14
    for idx, (h1, h2, card, insight) in enumerate(TAROT_SPECS):
        _, src_mp4 = masters[idx % len(masters)]
        p1 = os.path.join(TMP_DIR, f"4k_t_{idx}_h.png")
        p2 = os.path.join(TMP_DIR, f"4k_t_{idx}_r.png")
        make_4k_vertical_hook_png(h1, h2, "HEADPHONES ON  |  432Hz SIGNAL", p1)
        make_4k_vertical_reveal_png("ORACLE SYSTEMS // 432Hz TAROT", card, insight, "SHOP COLLECTOR DROPS - LINK IN BIO", p2)
        out_fp = os.path.join(VIRAL_DIR, f"Tarot_Viral_{idx:02d}.mp4")
        if render_4k_short_direct(src_mp4, 14 + (idx % 5) * 4, p1, p2, out_fp, ffmpeg, use_nvenc):
            ok_t += 1
            mastered[os.path.basename(out_fp)] = {"path": out_fp, "sig": file_sig(out_fp), "mastered_utc": datetime.now(timezone.utc).isoformat(), "spec": "NATIVE_4K_VERTICAL_BT709_14LUFS"}

    state["mastered"] = mastered
    state["updated_utc"] = datetime.now(timezone.utc).isoformat()
    with open(MASTER_STATE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, indent=2)

    print("-" * 80)
    print(f" [VISUAL OVERHAUL DONE] Thumbnails={thumbs_ok}/{len(masters)} | 4K_Codex={ok_c}/6 | 4K_Tarot={ok_t}/9")
    print("=" * 80)


if __name__ == "__main__":
    main()
