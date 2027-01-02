_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import glob
import json
import os
import shutil
import stat
import subprocess
import time
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
CLEAN_BG_DIR = os.path.join(ROOT, "deliverables", "clean_bg_shorts")
VIRAL_DIR = os.path.join(ROOT, "deliverables", "viral_shorts")
PREV_DIR = os.path.join(ROOT, "static", "previews")
TMP_DIR = os.path.join(ROOT, "logs", "overlay_tmp")
MASTER_STATE = os.path.join(ROOT, "data", "cinema_mastered_state.json")

os.makedirs(CLEAN_BG_DIR, exist_ok=True)
os.makedirs(VIRAL_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

TAROT_HOOKS = [
    ("STOP SCROLLING", "THIS 432Hz SIGNAL FOUND YOU", "0 // THE FOOL", "A bold reset unlocks an unexpected opening this week."),
    ("WAIT 3 SECONDS", "BEFORE YOU SKIP THIS PULL", "I // THE MAGICIAN", "Everything you need is already in your hands. Execute."),
    ("SILENT SHIFT", "LISTEN WITH HEADPHONES", "II // HIGH PRIESTESS", "Trust the pattern you noticed twice today."),
    ("ABUNDANCE CODE", "432Hz + 4D GEOMETRY", "III // THE EMPRESS", "Creative momentum compounds faster than you expect."),
    ("LOCK IN NOW", "DON'T IGNORE THIS SIGN", "IV // THE EMPEROR", "Structure turns chaos into predictable income."),
    ("DECODE THIS", "MOST PEOPLE SCROLL PAST", "V // THE HIEROPHANT", "Master the fundamentals before scaling."),
    ("ALIGNMENT CHECK", "BREATHE IN FOR 4 SECONDS", "VI // THE LOVERS", "One aligned decision replaces ten forced ones."),
    ("MOMENTUM SURGE", "GREEN LIGHT DETECTED", "VII // THE CHARIOT", "Cut the distractions and press forward."),
    ("QUIET POWER", "HOLD THIS FREQUENCY", "VIII // STRENGTH", "Calm persistence wins every long game."),
]

CODEX_HOOKS = [
    ("CDX-001", "ONLY 144 EXIST", "S.T.F.U.A.M.Y.O.F.B.", "Before observation, every symbol holds infinite states.", "$28"),
    ("CDX-002", "ONLY 233 EXIST", "W.I.T.A.F.I.W.W.P.", "Until a boundary folds flat ink across space.", "$29"),
    ("CDX-003", "ONLY 377 EXIST", "D.F.W.M.A.I.W.F.W.Y.", "Turning silent geometry into a living signal.", "$31"),
    ("CDX-004", "ONLY 610 EXIST", "T.M.C.H.B.A.F.E.", "Travels through time at the speed of recognition.", "$34"),
    ("CDX-005", "ONLY 987 EXIST", "I.J.W.T.G.T.F.H.", "Inverting surface and meaning on one continuous edge.", "$39"),
    ("CDX-006", "FINAL APEX DROP", "I.D.K.W.T.F.I.D.", "Where the observer creates the code and resets the loop.", "$47"),
]


def font(sz):
    for fn in ("impact.ttf", "arialbd.ttf", "segoeuib.ttf", "consolab.ttf"):
        fp = os.path.join(r"C:\Windows\Fonts", fn)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_centered(draw, text, y, fnt, fill, stroke_fill=(0, 0, 0), sw=5):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    x = (1080 - tw) // 2
    draw.text((x, y), text, font=fnt, fill=fill, stroke_width=sw, stroke_fill=stroke_fill)


def make_hook_png(top_line, sub_line, out_png):
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((60, 220, 1020, 500), radius=28, fill=(5, 12, 28, 225), outline=(56, 189, 248, 255), width=5)
    draw_centered(d, top_line, 255, font(86), (250, 204, 21, 255))
    draw_centered(d, sub_line, 385, font(44), (240, 249, 255, 255), sw=3)
    d.rounded_rectangle((170, 1590, 910, 1705), radius=40, fill=(6, 78, 59, 235), outline=(52, 211, 153, 255), width=4)
    draw_centered(d, "WATCH TO THE END (432Hz)", 1622, font(40), (255, 255, 255, 255), sw=2)
    img.save(out_png)


def make_reveal_png(badge, headline, body_line, cta_line, out_png, art_jpg=None):
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((170, 160, 910, 248), radius=36, fill=(6, 24, 48, 242), outline=(56, 189, 248, 255), width=4)
    draw_centered(d, badge, 182, font(38), (56, 189, 248, 255), sw=2)

    if art_jpg and os.path.exists(art_jpg):
        art = Image.open(art_jpg).convert("RGBA")
        art.thumbnail((560, 560), Image.Resampling.LANCZOS)
        ax, ay = (1080 - art.width) // 2, 535
        d.rounded_rectangle((ax - 12, ay - 12, ax + art.width + 12, ay + art.height + 12), radius=24, fill=(6, 12, 26, 245), outline=(52, 211, 153, 255), width=5)
        img.paste(art, (ax, ay), art)
        card_y = 1165
    else:
        card_y = 1230

    d.rounded_rectangle((55, card_y, 1025, card_y + 265), radius=28, fill=(5, 14, 30, 242), outline=(52, 211, 153, 255), width=4)
    draw_centered(d, headline, card_y + 30, font(60), (250, 204, 21, 255), sw=4)
    words, lines, cur = body_line.split(), [], ""
    for w in words:
        if len(cur + " " + w) <= 34:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    for i, ln in enumerate(lines[:2]):
        draw_centered(d, ln, card_y + 118 + i * 54, font(38), (241, 245, 249, 255), sw=2)

    d.rounded_rectangle((95, 1590, 985, 1720), radius=42, fill=(5, 150, 105, 245), outline=(167, 243, 208, 255), width=4)
    draw_centered(d, cta_line, 1626, font(40), (255, 255, 255, 255), sw=2)
    img.save(out_png)


def safe_replace(tmp_mp4, dst_mp4):
    for attempt in range(5):
        try:
            if os.path.exists(dst_mp4):
                os.chmod(dst_mp4, stat.S_IWRITE)
            os.replace(tmp_mp4, dst_mp4)
            return True
        except PermissionError:
            time.sleep(0.8 * (attempt + 1))
    with open(tmp_mp4, "rb") as sf, open(dst_mp4, "wb") as df:
        shutil.copyfileobj(sf, df)
    os.remove(tmp_mp4)
    return True


def build_clean_backgrounds(ffmpeg):
    vault_mp4s = sorted([f for f in glob.glob(os.path.join(VAULT_DIR, "*.mp4")) if ".tmp." not in f and ".master." not in f])
    if not vault_mp4s:
        print("  [ABORT] No raw 4K vault MP4s found in Content_Vault_52Weeks/")
        return []
    bgs = []
    for i in range(9):
        bg_fp = os.path.join(CLEAN_BG_DIR, f"Clean_BG_{i:02d}.mp4")
        bgs.append(bg_fp)
        if os.path.exists(bg_fp) and os.path.getsize(bg_fp) > 1_000_000:
            continue
        src = vault_mp4s[i % len(vault_mp4s)]
        tmp = os.path.join(TMP_DIR, f"bg_{i:02d}.tmp.mp4")
        # Extract 20s center 9:16 vertical slice from raw 4K volumetric render (ZERO baked text!)
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", str(8 + (i % 4) * 5), "-t", "20", "-i", src,
            "-vf", "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920:flags=lanczos,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            tmp,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
        if r.returncode == 0 and os.path.exists(tmp):
            safe_replace(tmp, bg_fp)
            print(f"  [CLEAN BG {i+1}/9] Extracted text-free 9:16 background from {os.path.basename(src)}")
        else:
            print(f"  [BG ERR {i+1}/9] {(r.stderr or '')[:120]}")
    return [b for b in bgs if os.path.exists(b)]


def composite(bg_mp4, hook_png, rev_png, out_mp4, ffmpeg):
    tmp = os.path.join(TMP_DIR, os.path.basename(out_mp4) + ".clean.mp4")
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", bg_mp4, "-i", hook_png, "-i", rev_png,
        "-filter_complex", "[0:v][1:v]overlay=0:0:enable='between(t,0,4.2)'[v1];[v1][2:v]overlay=0:0:enable='between(t,4.2,20)'[vout]",
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        tmp,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
    if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 500_000:
        return safe_replace(tmp, out_mp4)
    return False


def main():
    print("\n" + "=" * 78)
    print(" [2/3] REBUILDING ALL 15 SHORTS FROM CLEAN 4K VAULT (ELIMINATES GHOST TEXT)")
    print("=" * 78)
    subprocess.run(["taskkill", "/F", "/IM", "Microsoft.Media.Player.exe"], capture_output=True, creationflags=_NO_WIN_FLAG)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("  [ABORT] ffmpeg missing in PATH.")
        return

    bgs = build_clean_backgrounds(ffmpeg)
    if not bgs:
        return

    rebuilt_names = []
    ok_c, ok_t = 0, 0

    # Rebuild 6 Codex Shorts FIRST (zero ghost Tarot text!)
    for idx, (sku, h1, code, line, price) in enumerate(CODEX_HOOKS):
        bg = bgs[idx % len(bgs)]
        p1 = os.path.join(TMP_DIR, f"clean_c_{sku}_h.png")
        p2 = os.path.join(TMP_DIR, f"clean_c_{sku}_r.png")
        art = os.path.join(PREV_DIR, f"{sku}.jpg")
        make_hook_png(h1, f"FIBONACCI DROP {sku} // {price}", p1)
        make_reveal_png(f"ORACLE CODEX // {sku}", code, line, f"CLAIM {sku} ({price}) - LINK IN BIO", p2, art_jpg=art)
        out_c = os.path.join(VIRAL_DIR, f"Codex_Viral_{sku}.mp4")
        if composite(bg, p1, p2, out_c, ffmpeg):
            ok_c += 1
            rebuilt_names.append(os.path.basename(out_c))
            print(f"  [CLEAN CODEX {idx+1}/6] {os.path.basename(out_c)} ({round(os.path.getsize(out_c)/1048576, 1)} MB)")

    # Rebuild 9 Tarot Shorts from clean backgrounds
    for idx, (h1, h2, card, insight) in enumerate(TAROT_HOOKS):
        bg = bgs[idx % len(bgs)]
        p1 = os.path.join(TMP_DIR, f"clean_t_{idx}_h.png")
        p2 = os.path.join(TMP_DIR, f"clean_t_{idx}_r.png")
        make_hook_png(h1, h2, p1)
        make_reveal_png("ORACLE SYSTEMS // 432Hz TAROT", card, insight, "SHOP COLLECTOR DROPS - LINK IN BIO", p2)
        out_t = os.path.join(VIRAL_DIR, f"Tarot_Viral_{idx:02d}.mp4")
        if composite(bg, p1, p2, out_t, ffmpeg):
            ok_t += 1
            rebuilt_names.append(os.path.basename(out_t))
            print(f"  [CLEAN TAROT {idx+1}/9] {os.path.basename(out_t)} ({round(os.path.getsize(out_t)/1048576, 1)} MB)")

    # Clear rebuilt shorts from cinema_mastered_state.json so Cinema Mastering upgrades them cleanly
    if os.path.exists(MASTER_STATE):
        st = json.load(open(MASTER_STATE, encoding="utf-8-sig"))
        m = st.get("mastered") or {}
        for nm in rebuilt_names:
            m.pop(nm, None)
        st["mastered"] = m
        with open(MASTER_STATE, "w", encoding="utf-8", newline="\n") as f:
            json.dump(st, f, indent=2)

    print("-" * 78)
    print(f" [DONE] Cleanly rebuilt {ok_c}/6 Codex + {ok_t}/9 Tarot Shorts (0 ghost text!)")
    print("=" * 78)


if __name__ == "__main__":
    main()
