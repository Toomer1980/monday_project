_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import argparse
import asyncio
import json
import math
import random
import re
import subprocess
import time
import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
DECK_DIR = os.path.join(PDIR, "assets", "tarot_deck")
SHORTS_DIR = os.path.join(PDIR, "Content_Vault_4D_Shorts")
WORK_DIR = os.path.join(PDIR, "logs", "cinema_shorts_work")
MANIFEST_P = os.path.join(PDIR, "data", "verified_deck_manifest.json")
os.makedirs(WORK_DIR, exist_ok=True)

VERTS4 = np.array([[x, y, z, w] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1) for w in (-1, 1)], dtype=np.float32)
EDGES4 = [(i, j) for i in range(16) for j in range(i + 1, 16) if np.sum(np.abs(VERTS4[i] - VERTS4[j]) > 0.1) == 1]


def detect_encoder():
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=6, creationflags=_NO_WIN_FLAG)
        if "h264_nvenc" in r.stdout:
            t = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=128x128:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True, text=True, timeout=8, creationflags=_NO_WIN_FLAG)
            if t.returncode == 0:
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


def synth_warm_female(text, out_mp3, accent="Irish"):
    voices = (
        ["en-AU-NatashaNeural", "en-IE-EmilyNeural", "en-AU-FreyaNeural"]
        if accent.lower().startswith("aus")
        else ["en-IE-EmilyNeural", "en-AU-NatashaNeural", "en-AU-FreyaNeural"]
    )
    for i in range(4):
        try:
            if os.path.exists(out_mp3):
                os.remove(out_mp3)
            async def _r(vn=voices[i % len(voices)]):
                await edge_tts.Communicate(text, voice=vn, rate="-3%", pitch="+0Hz").save(out_mp3)
            asyncio.run(_r())
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 1500:
                time.sleep(0.9)
                return voices[i % len(voices)]
        except Exception:
            time.sleep(2.0 * (i + 1))
    raise RuntimeError("TTS failed for Ultra-HD Short")


def audio_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    try:
        return max(4.0, float(r.stdout.strip()))
    except Exception:
        return 8.0


def render_ultra_vertical_scene(card_item, step_kicker, hook_line, aud_mp3, out_mp4, dur, enc_args):
    """Native 1080x1920 @ 30fps live 4D Tesseract + 5D Mobius Strip + Internal Living-Card Plasma Shader."""
    W, H, FPS = 1080, 1920, 30
    loop_sec = 4.0
    n_frames = int(loop_sec * FPS)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = (xx - W * 0.5) / (W * 0.5), (yy - H * 0.48) / (H * 0.5)
    rad = np.sqrt(dx * dx + dy * dy)
    base_bg = Image.fromarray(np.stack([
        np.clip(4 + 46 * np.exp(-rad * 2.1), 0, 255),
        np.clip(7 + 36 * np.exp(-rad * 2.0), 0, 255),
        np.clip(20 + 68 * np.exp(-rad * 1.7), 0, 255),
    ], axis=-1).astype(np.uint8), mode="RGB").convert("RGBA")

    cw, ch = 740, 1110
    px, py = (W - cw) // 2, 345
    cim_rgb = Image.open(os.path.join(DECK_DIR, f"{card_item['slug']}.png")).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
    c_arr = np.asarray(cim_rgb, dtype=np.float32)
    cyy, cxx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    cyn, cxn = cyy / ch, cxx / cw
    core_dist = ((cxn - 0.5) / 0.36) ** 2 + ((cyn - 0.47) / 0.30) ** 2
    inner_mask = np.clip(1.0 - core_dist, 0.0, 1.0) ** 1.15
    lum = (0.299 * c_arr[:, :, 0] + 0.587 * c_arr[:, :, 1] + 0.114 * c_arr[:, :, 2]) / 255.0
    energy_mask = inner_mask * np.clip((lum - 0.12) * 2.1, 0.0, 1.0)
    gold_mask = np.clip((lum - 0.35) * 2.3, 0.0, 1.0)
    r_core = np.sqrt((cxn - 0.5) ** 2 + (cyn - 0.47) ** 2)

    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hud)
    hd.rectangle([0, 0, W, 265], fill=(3, 5, 16, 224))
    hd.rectangle([0, H - 355, W, H], fill=(3, 5, 16, 236))
    hd.line([(72, 265), (W - 72, 265)], fill=(250, 204, 21, 215), width=3)
    hd.line([(72, H - 355), (W - 72, H - 355)], fill=(56, 189, 248, 215), width=3)

    f_k = load_font(34)
    kb = hd.textbbox((0, 0), step_kicker.upper(), font=f_k)
    hd.text((W // 2 - (kb[2] - kb[0]) // 2, 90), step_kicker.upper(), font=f_k, fill=(56, 228, 255, 255))
    cname = card_item["title"].split("//")[-1].strip()
    f_t = load_font(64)
    tb = hd.textbbox((0, 0), cname, font=f_t)
    hd.text((W // 2 - (tb[2] - tb[0]) // 2, 162), cname, font=f_t, fill=(250, 204, 21, 255))
    f_h = load_font(44)
    hb = hd.textbbox((0, 0), hook_line.upper()[:28], font=f_h)
    hd.text((W // 2 - (hb[2] - hb[0]) // 2, H - 298), hook_line.upper()[:28], font=f_h, fill=(254, 240, 138, 255))
    cta = "TAP LINK FOR LIVE 4D TESSERACT + 5D MOBIUS PORTAL"
    f_c = load_font(28)
    cb = hd.textbbox((0, 0), cta, font=f_c)
    hd.text((W // 2 - (cb[2] - cb[0]) // 2, H - 196), cta, font=f_c, fill=(226, 232, 240, 245))

    rng = random.Random(step_kicker + card_item["slug"])
    burst_sparks = [(rng.uniform(0, math.tau), rng.uniform(0, 1.0), rng.uniform(200, 500), rng.choice([3, 4, 5, 6]), rng.random() > 0.35) for _ in range(85)]
    u_mob = np.linspace(0, math.tau, 84, endpoint=True)

    loop_mp4 = out_mp4 + ".loop.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + enc_args + [loop_mp4],
        stdin=subprocess.PIPE,
    )
    cx_p, cy_p = W // 2, H // 2
    for fi in range(n_frames):
        ph = (fi / float(n_frames)) * math.tau
        fr = base_bg.copy()

        # 1) 4D Tesseract + 5D Mobius ribbon behind vertical card
        geo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(geo)
        for vv, col, lw in ((-0.32, (56, 228, 255, 115), 4), (0.0, (250, 204, 21, 130), 5), (0.32, (168, 85, 247, 110), 4)):
            pts_m = []
            for u in u_mob:
                uu = u + ph
                rm = 1.65 + vv * math.cos(uu * 0.5)
                xm, ym, zm = rm * math.cos(uu), rm * math.sin(uu), vv * math.sin(uu * 0.5)
                yt = ym * 0.65 - zm * 0.76
                zt = ym * 0.76 + zm * 0.65
                sc = 460.0 / (3.8 - zt * 0.4)
                pts_m.append((cx_p + xm * sc, cy_p + yt * sc))
            gd.line(pts_m, fill=col, width=lw)

        c1, s1 = math.cos(ph), math.sin(ph)
        c2, s2 = math.cos(ph * 2.0), math.sin(ph * 2.0)
        x4, w4 = VERTS4[:, 0] * c1 - VERTS4[:, 3] * s1, VERTS4[:, 0] * s1 + VERTS4[:, 3] * c1
        y4, z4 = VERTS4[:, 1] * c2 - VERTS4[:, 2] * s2, VERTS4[:, 1] * s2 + VERTS4[:, 2] * c2
        p4 = 2.7 / (3.3 - w4 * 0.72)
        sc3 = 410.0 / (4.1 - (z4 * p4) * 0.55)
        pts2 = [(cx_p + x4[k] * p4[k] * sc3[k], cy_p + y4[k] * p4[k] * sc3[k], w4[k]) for k in range(16)]
        for i, j in EDGES4:
            gd.line([(pts2[i][0], pts2[i][1]), (pts2[j][0], pts2[j][1])], fill=((250, 204, 21, 165) if (pts2[i][2] + pts2[j][2]) > 0 else (56, 228, 255, 155)), width=4)
        fr = Image.alpha_composite(fr, geo)

        # 2) Living internal-card plasma shader
        wdx = (np.sin(cyn * 20.0 - ph * 2.0) * 10.5 + np.cos((cxn + cyn) * 14.0 + ph) * 5.5) * energy_mask
        wdy = (np.cos(cxn * 18.0 + ph * 2.0) * 10.5 + np.sin((cxn - cyn) * 13.0 - ph) * 5.5) * energy_mask
        sx = np.clip((cxx + wdx).astype(np.int32), 0, cw - 1)
        sy = np.clip((cyy + wdy).astype(np.int32), 0, ch - 1)
        live_c = c_arr[sy, sx].copy()
        pulse = (0.5 + 0.5 * np.sin(r_core * 32.0 - ph * 2.0)) * energy_mask
        sweep = (fi / float(n_frames)) * 2.4 - 0.6
        sheen = np.exp(-(((cxn + cyn * 0.65) - sweep) ** 2) * 30.0) * gold_mask
        live_c[:, :, 0] = np.clip(live_c[:, :, 0] + pulse * 52.0 + sheen * 95.0, 0, 255)
        live_c[:, :, 1] = np.clip(live_c[:, :, 1] + pulse * 42.0 + sheen * 82.0, 0, 255)
        live_c[:, :, 2] = np.clip(live_c[:, :, 2] + pulse * 36.0 + sheen * 45.0, 0, 255)
        live_im = Image.fromarray(live_c.astype(np.uint8), mode="RGB").convert("RGBA")
        ImageDraw.Draw(live_im).rounded_rectangle([3, 3, cw - 4, ch - 4], radius=28, outline=(250, 204, 21, 240), width=5)

        bob = int(math.sin(ph) * 18)
        hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(hl).rounded_rectangle([px - 24, py + bob - 24, px + cw + 24, py + bob + ch + 24], radius=36, fill=(250, 204, 21, int(92 + 44 * math.sin(ph * 2))))
        fr = Image.alpha_composite(fr, hl.filter(ImageFilter.GaussianBlur(radius=24)))
        fr.alpha_composite(live_im, (px, py + bob))

        em = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(em)
        card_cx, card_cy = px + cw // 2, py + bob + int(ch * 0.47)
        for ang0, t_off, max_r, er, is_g in burst_sparks:
            prog = (t_off + fi / float(n_frames)) % 1.0
            dist = prog * max_r
            ang = ang0 + prog * 0.45
            x, y = card_cx + math.cos(ang) * dist, card_cy + math.sin(ang) * dist - prog * 75.0
            al = int(math.sin(prog * math.pi) * 220)
            sz = er + int(prog * 3)
            ed.ellipse([x - sz, y - sz, x + sz, y + sz], fill=((254, 215, 102, al) if is_g else (86, 228, 255, al)))
        fr = Image.alpha_composite(fr, em)
        fr = Image.alpha_composite(fr, hud).convert("RGB")
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait()

    mux = subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
        "-stream_loop", "-1", "-i", loop_mp4, "-i", aud_mp3,
        "-filter_complex",
        f"[0:v]fade=t=in:st=0:d=0.4,fade=t=out:st={max(0.4, dur - 0.4):.2f}:d=0.4[vout];"
        f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,highpass=f=75,equalizer=f=220:width_type=o:w=1.3:g=1.6,loudnorm=I=-16:TP=-1.5:LRA=11[aout]",
        "-map", "[vout]", "-map", "[aout]"] + enc_args + [
        "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.2f}", "-movflags", "+faststart", out_mp4,
    ], capture_output=True, text=True)
    if os.path.exists(loop_mp4):
        os.remove(loop_mp4)
    if mux.returncode != 0:
        raise RuntimeError(mux.stderr[:220])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--short-file", type=str, default="Short_15_Victory_Unlocked_4D_MAX.mp4")
    ap.add_argument("--accent", type=str, default="Irish", choices=["Irish", "Australian"])
    args = ap.parse_args()

    enc_name, enc_args = detect_encoder()
    deck = json.load(open(MANIFEST_P, "r", encoding="utf-8"))
    rng = random.Random(args.short_file)
    pool = deck.copy()
    rng.shuffle(pool)
    while len(pool) < 3:
        pool.append(pool[0])
    cards3 = pool[:3]
    topic = re.sub(r"^Short_\d+_", "", args.short_file.replace("_4D_MAX.mp4", "")).replace("_", " ")
    job = os.path.join(WORK_DIR, args.short_file.replace(".mp4", ""))
    os.makedirs(job, exist_ok=True)

    scenes = [
        (cards3[0], "4D TESSERACT // CARD 1", f"5D SHIFT: {topic}",
         f"Pause for three seconds as the four-dimensional tesseract turns to {cards3[0]['title'].split('//')[-1].strip()} for your {topic} transmission. Everything built in stillness is locking cleanly into place."),
        (cards3[1], "5D MOBIUS // CARD 2", "TIMELINE TURNING UPWARD",
         f"On the turning edge of the Mobius horizon rises {cards3[1]['title'].split('//')[-1].strip()}. Watch for a welcome opening or clean financial signal over the next seventy-two hours."),
        (cards3[2], "SOVEREIGN OUTCOME // CARD 3", "CLAIM YOUR 5D READING",
         f"And sealing your spread: {cards3[2]['title'].split('//')[-1].strip()}. Comment to claim this alignment, and tap the description link to enter the live 4D Tesseract and 5D Mobius Portal."),
    ]

    parts = []
    for i, (cd, kick, hook, script) in enumerate(scenes, 1):
        aud_p = os.path.join(job, f"s{i}.mp3")
        mp4_p = os.path.join(job, f"s{i}.mp4")
        v_used = synth_warm_female(script, aud_p, accent=args.accent)
        render_ultra_vertical_scene(cd, kick, hook, aud_p, mp4_p, audio_dur(aud_p), enc_args)
        parts.append(mp4_p)
        print(f"  [ULTRA 1080p/30fps SHORT {i}/3] ({enc_name} | {v_used})")

    lst = os.path.join(job, "list.txt")
    with open(lst, "w", encoding="utf-8", newline="") as f:
        for p in parts:
            f.write("file '" + p.replace("\\", "/") + "'\n")
    out_mp4 = os.path.join(SHORTS_DIR, args.short_file)
    res = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out_mp4], capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    if res.returncode != 0:
        raise RuntimeError(res.stderr[:220])
    print(f"[ULTRA SHORT PASS] {out_mp4} ({os.path.getsize(out_mp4)/(1024**2):.1f} MB | Native 1080x1920 30fps 4D/5D)")


if __name__ == "__main__":
    main()
