import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import argparse
import asyncio
import datetime as dt
import json
import math
import random
import re
import subprocess
import sys
import time
import urllib.request

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
DECK_DIR = os.path.join(PDIR, "assets", "tarot_deck")
OUT_DIR = os.path.join(PDIR, "Content_Vault_4D_Full")
THUMB_DIR = os.path.join(PDIR, "Content_Vault_4D_Thumbnails")
WORK_DIR = os.path.join(PDIR, "logs", "real_reading_work")
MANIFEST_P = os.path.join(PDIR, "data", "verified_deck_manifest.json")
for _d in (OUT_DIR, THUMB_DIR, WORK_DIR):
    os.makedirs(_d, exist_ok=True)

VERTS4 = np.array([[x, y, z, w] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1) for w in (-1, 1)], dtype=np.float32)
EDGES4 = [(i, j) for i in range(16) for j in range(i + 1, 16) if np.sum(np.abs(VERTS4[i] - VERTS4[j]) > 0.1) == 1]

MEANINGS = {
    "the_magician": "sovereign creation, skill convergence, and translating 4D vision into physical architecture",
    "wheel_of_fortune": "a decisive Mobius turning point where financial timing and destiny rotate sharply in your favour",
    "the_star": "quiet 5D clarity after static, restored alignment, and unmistakable magnetic direction",
    "the_sun": "radiant solar visibility, clean compounding abundance, and breakthroughs that can no longer stay hidden",
    "the_world": "completing an exhausting cycle and stepping into sovereign command over a wider horizon",
    "ace_of_pentacles": "a concrete new financial seed, contract, or high-value portal materialising right in your hands",
    "the_empress": "effortless creative magnetism, compounding wealth, and abundance multiplying without friction",
    "the_emperor": "disciplined structure, sovereign boundaries, and calm executive authority over your realm",
    "the_high_priestess": "quiet discernment, deep 5D intuition, and seeing three moves ahead of the crowd",
    "the_chariot": "focused willpower and smooth forward acceleration carrying you straight past every old barrier",
}


def detect_encoder():
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=6)
        if "h264_nvenc" in r.stdout:
            test = subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=128x128:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
                capture_output=True, text=True, timeout=8,
            )
            if test.returncode == 0:
                return ("h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18", "-pix_fmt", "yuv420p"])
    except Exception:
        pass
    return ("libx264", ["-c:v", "libx264", "-preset", "fast", "-crf", "18", "-threads", "2", "-pix_fmt", "yuv420p"])


def load_font(size):
    for p in (r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_verified_spread(week_num=2):
    if os.path.exists(MANIFEST_P):
        try:
            items = json.load(open(MANIFEST_P, "r", encoding="utf-8"))
            if items:
                rng = random.Random(int(week_num) * 7919)
                pool = items.copy()
                rng.shuffle(pool)
                out = []
                for it in pool:
                    sl = it["slug"]
                    nm = it["title"].split("//")[-1].strip()
                    out.append((sl, nm, MEANINGS.get(sl, "warm 5D clarity, alignment, and upward momentum")))
                while len(out) < 5:
                    out.append(out[len(out) % len(out)])
                return out[:5]
        except Exception:
            pass
    return [("the_magician", "THE MAGICIAN", MEANINGS["the_magician"])] * 5


def perspective_tilt(img_rgba, tilt_dir=0):
    if tilt_dir == 0:
        return img_rgba
    w, h = img_rgba.size
    dy = int(h * 0.055)
    dst = [(0, dy), (w, 0), (w, h), (0, h - dy)] if tilt_dir < 0 else [(0, 0), (w, dy), (w, h - dy), (0, h)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    coeffs = np.linalg.solve(np.array(m, dtype=np.float64), np.array([c for pt in src for c in pt], dtype=np.float64))
    return img_rgba.transform((w, h), Image.Transform.PERSPECTIVE, coeffs.tolist(), Image.Resampling.BICUBIC)


def generate_deep_4d5d_prose(topic, ch_title, card_name, card_meaning, target_words):
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as r:
            models = [m.get("name", "") for m in json.loads(r.read().decode("utf-8")).get("models", [])]
        usable = [m for m in models if not any(b in m.lower() for b in (":0.5b", ":1b", ":1.5b", "tinyllama"))]
        if usable:
            prompt = (
                f"You are a warm, articulate, deeply intuitive spiritual guide narrating a flagship 4D Tesseract and 5D Mobius tarot transmission on '{topic}'. "
                f"Write approximately {target_words} words of rich, soothing, non-repetitive spoken prose for '{ch_title}', centering on '{card_name}' ({card_meaning}). "
                f"Weave in subtle imagery of turning timelines, inner stillness, clarity, and practical real-world breakthroughs. "
                f"Speak directly in warm second-person prose. Zero markdown, zero bullets, zero stage directions, zero repeated sentences."
            )
            payload = json.dumps({
                "model": usable[0], "prompt": prompt, "stream": False,
                "options": {"temperature": 0.74, "repeat_penalty": 1.24, "num_predict": int(target_words * 1.7)},
            }).encode("utf-8")
            req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=150) as resp:
                txt = re.sub(r"[#*`_]", "", json.loads(resp.read().decode("utf-8")).get("response", "").strip())
                if len(txt.split()) >= max(90, int(target_words * 0.50)):
                    return txt
    except Exception:
        pass

    # Rich multi-paragraph fallback prose scaled to full-length chapter pacing
    return (
        f"Settle into a calm, unhurried breath as the four-dimensional tesseract turns smoothly into {ch_title} for your reading on {topic}. "
        f"Rising directly to the centre of the Mobius horizon right now is {card_name}, carrying the clear, grounded resonance of {card_meaning}. "
        f"Notice how different this chapter feels from the seasons where you had to push uphill just to keep things moving. "
        f"Like a five-dimensional Mobius band where the hidden underside effortlessly becomes the sunlit surface, every quiet hour of preparation "
        f"you invested behind closed doors is now rotating straight into visible form. "
        f"When {card_name} steps forward inside a spread like this, it is not asking you to rush or over-explain your next move. "
        f"Instead, it invites you to recognise the clean opening forming directly in front of you over the coming days—a conversation, a decision, "
        f"or a financial alignment that feels remarkably natural once you stop second-guessing your own timing. "
        f"Let your shoulders drop, honour the clarity you already feel in your gut, and take the single steadiest step that matches the level you are stepping into, "
        f"as the tesseract locks this frequency in place and brings the next card of your transmission into the light."
    )


def synth_warm_female(text, out_mp3, accent="Irish"):
    voices = (
        ["en-AU-NatashaNeural", "en-IE-EmilyNeural", "en-AU-FreyaNeural", "en-GB-SoniaNeural"]
        if accent.lower().startswith("aus")
        else ["en-IE-EmilyNeural", "en-AU-NatashaNeural", "en-AU-FreyaNeural", "en-GB-SoniaNeural"]
    )
    last_err = None
    for i in range(4):
        v = voices[i % len(voices)]
        try:
            if os.path.exists(out_mp3):
                os.remove(out_mp3)
            async def _run(vn=v):
                await edge_tts.Communicate(text, voice=vn, rate="-4%", pitch="+0Hz").save(out_mp3)
            asyncio.run(_run())
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 1500:
                time.sleep(1.0)
                return v
        except Exception as ex:
            last_err = ex
            time.sleep(2.0 * (i + 1))
    raise RuntimeError(f"TTS failed: {last_err}")


def get_audio_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True,
    )
    try:
        return max(5.0, float(r.stdout.strip()))
    except Exception:
        return 25.0


def render_ultra_4d5d_chapter(aud_mp3, out_mp4, topic, ch_label, active_cards, focus_idx, dur_sec, enc_args, thumb_save_path=""):
    """True Full-HD 1920x1080 @ 30fps live 4D Tesseract + 5D Mobius Strip + Internal Living-Card Shader."""
    W, H, FPS = 1920, 1080, 30
    loop_sec = 6.0  # 180 unique seamlessly looping 1080p frames
    n_frames = int(loop_sec * FPS)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = (xx - W * 0.5) / (W * 0.5), (yy - H * 0.45) / (H * 0.5)
    rad = np.sqrt(dx * dx + dy * dy)
    base_bg = Image.fromarray(np.stack([
        np.clip(4 + 44 * np.exp(-rad * 2.1), 0, 255),
        np.clip(7 + 36 * np.exp(-rad * 2.0), 0, 255),
        np.clip(20 + 70 * np.exp(-rad * 1.65), 0, 255),
    ], axis=-1).astype(np.uint8), mode="RGB").convert("RGBA")

    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hud)
    hd.rectangle([0, 0, W, 104], fill=(3, 5, 16, 226))
    hd.line([(0, 104), (W, 104)], fill=(250, 204, 21, 215), width=3)
    hd.rectangle([0, H - 148, W, H], fill=(3, 5, 16, 236))
    hd.line([(0, H - 148), (W, H - 148)], fill=(56, 189, 248, 215), width=3)
    hd.text((58, 30), f"ORACLE SYSTEMS 4D TESSERACT & 5D MOBIUS  //  {topic.upper()[:42]}", font=load_font(31), fill=(56, 228, 255, 255))
    f_ch = load_font(40)
    cb = hd.textbbox((0, 0), ch_label.upper(), font=f_ch)
    hd.text((W // 2 - (cb[2] - cb[0]) // 2, H - 126), ch_label.upper(), font=f_ch, fill=(250, 204, 21, 255))
    cards_line = "  |  ".join(c[1] for c in active_cards)
    f_sub = load_font(23)
    sb = hd.textbbox((0, 0), cards_line, font=f_sub)
    hd.text((W // 2 - (sb[2] - sb[0]) // 2, H - 56), cards_line, font=f_sub, fill=(226, 232, 240, 245))

    n = len(active_cards)
    card_w, card_h = (356, 540) if n <= 3 else (302, 460)
    gap = 42 if n <= 3 else 28
    start_x = (W - (n * card_w + max(0, n - 1) * gap)) // 2
    base_y = 224 if n <= 3 else 258
    mid = (n - 1) / 2.0

    static_side_cards = []
    focus_pack = None
    for idx, (slug, cname, _m) in enumerate(active_cards):
        is_f = (idx == focus_idx)
        sc = 1.18 if is_f else 0.94
        cw, ch = int(card_w * sc), int(card_h * sc)
        px = start_x + idx * (card_w + gap) - (cw - card_w) // 2
        py = base_y - (ch - card_h) // 2 - (24 if is_f else 0)
        art_p = os.path.join(DECK_DIR, f"{slug}.png")
        if is_f:
            f_rgb = Image.open(art_p).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            f_arr = np.asarray(f_rgb, dtype=np.float32)
            cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)
            cyn, cxn = cyy / ch, cxx / cw
            core_dist = ((cxn - 0.5) / 0.36) ** 2 + ((cyn - 0.47) / 0.30) ** 2
            inner_m = np.clip(1.0 - core_dist, 0.0, 1.0) ** 1.15
            lum = (0.299 * f_arr[:, :, 0] + 0.587 * f_arr[:, :, 1] + 0.114 * f_arr[:, :, 2]) / 255.0
            e_mask = inner_m * np.clip((lum - 0.12) * 2.1, 0.0, 1.0)
            g_mask = np.clip((lum - 0.34) * 2.3, 0.0, 1.0)
            r_core = np.sqrt((cxn - 0.5) ** 2 + (cyn - 0.47) ** 2)
            focus_pack = (idx, px, py, cw, ch, f_arr, cxx, cyy, cxn, cyn, e_mask, g_mask, r_core)
        else:
            tilt = -1 if idx < mid else (1 if idx > mid else 0)
            cim = Image.open(art_p).convert("RGBA").resize((cw, ch), Image.Resampling.LANCZOS)
            ImageDraw.Draw(cim).rounded_rectangle([3, 3, cw - 4, ch - 4], radius=20, outline=(250, 204, 21, 215), width=4)
            cim = Image.alpha_composite(cim, Image.new("RGBA", (cw, ch), (4, 7, 18, 68)))
            cim = perspective_tilt(cim, tilt_dir=tilt)
            static_side_cards.append((idx, px, py, cim))

    rng = random.Random(ch_label)
    burst_sparks = [(rng.uniform(0, math.tau), rng.uniform(0, 1.0), rng.uniform(160, 440), rng.choice([3, 4, 5, 6]), rng.random() > 0.35) for _ in range(95)]
    u_mob = np.linspace(0, math.tau, 88, endpoint=True)

    loop_mp4 = out_mp4 + ".loop.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + enc_args + [loop_mp4],
        stdin=subprocess.PIPE,
    )
    cx_p, cy_p = W // 2, int(H * 0.48)
    for fi in range(n_frames):
        ph = (fi / float(n_frames)) * math.tau
        frame = base_bg.copy()

        # 1) REAL 4D TESSERACT + 5D MOBIUS STRIP BEHIND CARDS
        geo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(geo)

        # 5D Mobius flowing multi-strand ribbon
        for vv, col, lw in ((-0.32, (56, 228, 255, 115), 4), (0.0, (250, 204, 21, 130), 5), (0.32, (168, 85, 247, 110), 4)):
            pts_m = []
            for u in u_mob:
                uu = u + ph
                rm = 1.90 + vv * math.cos(uu * 0.5)
                xm, ym, zm = rm * math.cos(uu), rm * math.sin(uu), vv * math.sin(uu * 0.5)
                yt = ym * (0.48 + 0.12 * math.sin(ph)) - zm * 0.85
                zt = ym * 0.85 + zm * 0.48
                sc = 470.0 / (3.8 - zt * 0.42)
                pts_m.append((cx_p + xm * sc, cy_p + yt * sc))
            gd.line(pts_m, fill=col, width=lw)

        # 4D Tesseract (16 vertices, 32 glowing hyper-edges rotating in XW & YZ)
        c1, s1 = math.cos(ph), math.sin(ph)
        c2, s2 = math.cos(ph * 2.0), math.sin(ph * 2.0)
        x4 = VERTS4[:, 0] * c1 - VERTS4[:, 3] * s1
        w4 = VERTS4[:, 0] * s1 + VERTS4[:, 3] * c1
        y4 = VERTS4[:, 1] * c2 - VERTS4[:, 2] * s2
        z4 = VERTS4[:, 1] * s2 + VERTS4[:, 2] * c2
        p4 = 2.7 / (3.3 - w4 * 0.72)
        x3, y3, z3 = x4 * p4, y4 * p4, z4 * p4
        sc3 = 395.0 / (4.1 - z3 * 0.55)
        pts2 = [(cx_p + x3[k] * sc3[k], cy_p + y3[k] * sc3[k], w4[k]) for k in range(16)]
        for i, j in EDGES4:
            is_g = (pts2[i][2] + pts2[j][2]) > 0
            gd.line([(pts2[i][0], pts2[i][1]), (pts2[j][0], pts2[j][1])], fill=((250, 204, 21, 165) if is_g else (56, 228, 255, 155)), width=4)
        for px4, py4, _w4 in pts2:
            gd.ellipse([px4 - 7, py4 - 7, px4 + 7, py4 + 7], fill=(254, 240, 138, 220))
        frame = Image.alpha_composite(frame, geo)

        # 2) Side levitating ray-traced cards
        for idx, px, py, cim in static_side_cards:
            frame.alpha_composite(cim, (px, py + int(math.sin(ph + idx * 1.15) * 10)))

        # 3) Focused Living 4D/5D Card with boosted plasma swirl, shockwave pulse & sweeping foil sheen
        f_idx, fpx, fpy, fcw, fch, f_arr, cxx, cyy, cxn, cyn, e_mask, g_mask, r_core = focus_pack
        wdx = (np.sin(cyn * 20.0 - ph * 2.0) * 9.5 + np.cos((cxn + cyn) * 14.0 + ph) * 5.0) * e_mask
        wdy = (np.cos(cxn * 18.0 + ph * 2.0) * 9.5 + np.sin((cxn - cyn) * 13.0 - ph) * 5.0) * e_mask
        sx = np.clip((cxx + wdx).astype(np.int32), 0, fcw - 1)
        sy = np.clip((cyy + wdy).astype(np.int32), 0, fch - 1)
        live_c = f_arr[sy, sx].copy()
        pulse = (0.5 + 0.5 * np.sin(r_core * 32.0 - ph * 2.0)) * e_mask
        sweep = (fi / float(n_frames)) * 2.4 - 0.6
        sheen = np.exp(-(((cxn + cyn * 0.65) - sweep) ** 2) * 30.0) * g_mask
        live_c[:, :, 0] = np.clip(live_c[:, :, 0] + pulse * 52.0 + sheen * 95.0, 0, 255)
        live_c[:, :, 1] = np.clip(live_c[:, :, 1] + pulse * 42.0 + sheen * 82.0, 0, 255)
        live_c[:, :, 2] = np.clip(live_c[:, :, 2] + pulse * 36.0 + sheen * 45.0, 0, 255)
        live_im = Image.fromarray(live_c.astype(np.uint8), mode="RGB").convert("RGBA")
        ImageDraw.Draw(live_im).rounded_rectangle([3, 3, fcw - 4, fch - 4], radius=22, outline=(250, 204, 21, 245), width=4)

        fbob = int(math.sin(ph + f_idx * 1.15) * 15)
        hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(hl).rounded_rectangle([fpx - 22, fpy + fbob - 22, fpx + fcw + 22, fpy + fbob + fch + 22], radius=30, fill=(250, 204, 21, int(92 + 44 * math.sin(ph * 2))))
        frame = Image.alpha_composite(frame, hl.filter(ImageFilter.GaussianBlur(radius=24)))
        frame.alpha_composite(live_im, (fpx, fpy + fbob))

        # 4) Foreground 4D sparks erupting radially out of focused card
        em = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(em)
        fcx, fcy = fpx + fcw // 2, fpy + fbob + int(fch * 0.47)
        for ang0, t_off, max_r, er, is_g in burst_sparks:
            prog = (t_off + fi / float(n_frames)) % 1.0
            dist = prog * max_r
            ang = ang0 + prog * 0.45
            x = fcx + math.cos(ang) * dist
            y = fcy + math.sin(ang) * dist - prog * 62.0
            al = int(math.sin(prog * math.pi) * 220)
            sz = er + int(prog * 3)
            ed.ellipse([x - sz, y - sz, x + sz, y + sz], fill=((254, 215, 102, al) if is_g else (86, 228, 255, al)))
        frame = Image.alpha_composite(frame, em)

        frame = Image.alpha_composite(frame, hud).convert("RGB")
        if thumb_save_path and fi == n_frames // 2:
            frame.save(thumb_save_path, "JPEG", quality=95)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()

    mux = subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
        "-stream_loop", "-1", "-i", loop_mp4, "-i", aud_mp3,
        "-filter_complex",
        f"[0:v]fade=t=in:st=0:d=0.6,fade=t=out:st={max(0.6, dur_sec - 0.6):.2f}:d=0.6[vout];"
        f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,highpass=f=75,equalizer=f=220:width_type=o:w=1.3:g=1.6,equalizer=f=3200:width_type=o:w=1.4:g=-1.2,loudnorm=I=-16:TP=-1.5:LRA=11[aout]",
        "-map", "[vout]", "-map", "[aout]"] + enc_args + [
        "-c:a", "aac", "-b:a", "256k", "-t", f"{dur_sec:.2f}", "-movflags", "+faststart", out_mp4,
    ], capture_output=True, text=True)
    if os.path.exists(loop_mp4):
        os.remove(loop_mp4)
    if mux.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed: {mux.stderr[:240]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int, default=2)
    ap.add_argument("--topic", type=str, default="Silent Abundance & Financial Breakthrough")
    ap.add_argument("--target-minutes", type=int, default=10)
    ap.add_argument("--accent", type=str, default="Irish", choices=["Irish", "Australian"])
    ap.add_argument("--out-file", type=str, default="")
    args = ap.parse_args()

    enc_name, enc_args = detect_encoder()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", f"Week_{args.week:02d}_{args.topic}").strip("_")
    job_dir = os.path.join(WORK_DIR, slug)
    os.makedirs(job_dir, exist_ok=True)
    spread = load_verified_spread(args.week)
    words_per_ch = max(145, int((args.target_minutes * 140) / 7))

    chapters = [
        ("Chapter 1 - 4D Tesseract Portal & Collective Shift", spread[:1], 0),
        (f"Chapter 2 - Past Catalyst: {spread[0][1]}", spread[:1], 0),
        (f"Chapter 3 - Present Mobius Turning Point: {spread[1][1]}", spread[:2], 1),
        (f"Chapter 4 - 5D Guiding Signal: {spread[2][1]}", spread[:3], 2),
        (f"Chapter 5 - Radiant Breakthrough: {spread[3][1]}", spread[:4], 3),
        (f"Chapter 6 - Sovereign Mastery: {spread[4][1]}", spread[:5], 4),
        ("Chapter 7 - Complete 5-Card 4D/5D Integration", spread[:5], 3),
    ]

    print(f"=== ULTRA-HD 1080p/30fps 4D/5D FULL READING ({enc_name} | {args.accent} Female | ~{args.target_minutes} min): {slug} ===")
    part_mp4s, total_sec = [], 0.0
    thumb_out = os.path.join(THUMB_DIR, f"{slug}_REAL_Thumb.jpg")

    for idx, (ch_title, vis_cards, focus_i) in enumerate(chapters, 1):
        c_slug, c_name, c_meaning = vis_cards[focus_i]
        print(f"  [{idx}/7] 1080p/30fps 4D Tesseract + 5D Mobius + {args.accent} voice: {ch_title} ...")
        prose = generate_deep_4d5d_prose(args.topic, ch_title, c_name, c_meaning, words_per_ch)
        aud_p = os.path.join(job_dir, f"ch{idx:02d}.mp3")
        mp4_p = os.path.join(job_dir, f"ch{idx:02d}.mp4")
        v_used = synth_warm_female(prose, aud_p, accent=args.accent)
        dur = get_audio_duration(aud_p)
        render_ultra_4d5d_chapter(aud_p, mp4_p, args.topic, ch_title, vis_cards, focus_i, dur, enc_args, thumb_save_path=(thumb_out if idx == 6 else ""))
        part_mp4s.append(mp4_p)
        total_sec += dur
        print(f"        [PASS] {dur:.1f}s Ultra-HD chapter ({v_used}) | Total: {total_sec/60.0:.2f} min")

    list_txt = os.path.join(job_dir, "concat.txt")
    with open(list_txt, "w", encoding="utf-8", newline="") as f:
        for p in part_mp4s:
            f.write("file '" + p.replace("\\", "/") + "'\n")
    final_mp4 = args.out_file if args.out_file else os.path.join(OUT_DIR, f"{slug}_REAL_FULL.mp4")
    res = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list_txt, "-c", "copy", "-movflags", "+faststart", final_mp4], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr[:240])
    print(f"\n[ULTRA-HD FULL COMPLETE] {final_mp4} ({os.path.getsize(final_mp4)/(1024**2):.1f} MB | {total_sec/60.0:.2f} min | 1080p/30fps 4D/5D)")


if __name__ == "__main__":
    main()
