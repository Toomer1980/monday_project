_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import argparse
import datetime as dt
import glob
import hashlib
import json
import math
import os
import py_compile
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
os.chdir(PDIR)
sys.path.insert(0, os.path.join(PDIR, "Modules"))

ARCANA_DECK = [
    {
        "id": "the_magician",
        "numeral": "I",
        "name": "THE MAGICIAN",
        "subtitle": "SOVEREIGN CREATION",
        "accent": [56, 228, 255],
        "secondary": [250, 204, 21],
        "meaning": "Every tool, signal, and resource you need is already aligned in your hands. A decisive move now converts raw vision into tangible wealth and authority.",
    },
    {
        "id": "the_empress",
        "numeral": "III",
        "name": "THE EMPRESS",
        "subtitle": "MAGNETIC ABUNDANCE",
        "accent": [250, 204, 21],
        "secondary": [52, 211, 153],
        "meaning": "A fertile cycle of compounding returns is opening around your work. What you cultivate with discipline now multiplies effortlessly.",
    },
    {
        "id": "wheel_of_fortune",
        "numeral": "X",
        "name": "WHEEL OF FORTUNE",
        "subtitle": "SUDDEN WINDFALL SHIFT",
        "accent": [192, 132, 252],
        "secondary": [250, 204, 21],
        "meaning": "The cycle turns sharply in your favor. An unexpected doorway, payout, or high-value connection is locking into trajectory faster than anticipated.",
    },
    {
        "id": "the_star",
        "numeral": "XVII",
        "name": "THE STAR",
        "subtitle": "DESTINY ALIGNMENT",
        "accent": [56, 189, 248],
        "secondary": [224, 242, 254],
        "meaning": "Static clears and precision returns. You are stepping into a high-visibility phase where your signature work draws the exact audience meant for it.",
    },
    {
        "id": "the_sun",
        "numeral": "XIX",
        "name": "THE SUN",
        "subtitle": "RADIANT BREAKTHROUGH",
        "accent": [253, 224, 71],
        "secondary": [251, 146, 60],
        "meaning": "Unmistakable victory, clarity, and expansion. Hidden bottlenecks dissolve in broad daylight as momentum accelerates across every stream.",
    },
    {
        "id": "the_world",
        "numeral": "XXI",
        "name": "THE WORLD",
        "subtitle": "EMPIRE COMPLETION",
        "accent": [129, 140, 248],
        "secondary": [56, 228, 255],
        "meaning": "A major chapter completes at full scale. Everything you built locks together into a sovereign, self-sustaining system ready for global reach.",
    },
    {
        "id": "ace_of_pentacles",
        "numeral": "ACE",
        "name": "ACE OF PENTACLES",
        "subtitle": "GOLDEN OPPORTUNITY",
        "accent": [52, 211, 153],
        "secondary": [250, 204, 21],
        "meaning": "A concrete financial seed lands directly in your path. Say yes with speed and structure—this single doorway carries long-term compounding value.",
    },
]


def load_font(size, serif=False):
    cands = (
        [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"]
        if serif
        else [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def get_public_url():
    p = os.path.join(PDIR, "config", "public_url.txt")
    if os.path.exists(p):
        u = open(p, "r", encoding="utf-8").read().strip().rstrip("/")
        if u.startswith("http"):
            return u
    return "http://127.0.0.1:8000"


def _draw_sacred_geometry(gd, cx, cy, rad, accent, secondary, seed_idx):
    accent = tuple(accent)
    secondary = tuple(secondary)
    for k in range(3):
        r = rad * (1.0 - k * 0.14)
        col = (*accent, 210 - k * 35) if k % 2 == 0 else (*secondary, 200 - k * 35)
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=3 if k == 0 else 2)

    for deg in range(0, 360, 15):
        a = math.radians(deg)
        r1 = rad * (0.92 if deg % 45 == 0 else 0.96)
        r2 = rad * 1.04
        gd.line([(cx + math.cos(a) * r1, cy + math.sin(a) * r1), (cx + math.cos(a) * r2, cy + math.sin(a) * r2)], fill=(*secondary, 185), width=2)

    verts = [[x, y, z, wv] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1) for wv in (-1, 1)]
    th1 = 0.45 + seed_idx * 0.42
    th2 = 0.65 + seed_idx * 0.31
    pts = []
    for x, y, z, wv in verts:
        x1, w1 = x * math.cos(th1) - wv * math.sin(th1), x * math.sin(th1) + wv * math.cos(th1)
        y1, z1 = y * math.cos(th2) - z * math.sin(th2), y * math.sin(th2) + z * math.cos(th2)
        wp = 2.4 / (3.4 - w1)
        zp = 2.4 / (4.1 - z1 * wp)
        pts.append((cx + x1 * wp * zp * rad * 0.56, cy + y1 * wp * zp * rad * 0.56))
    for i in range(16):
        for j in range(i + 1, 16):
            if sum(abs(verts[i][k] - verts[j][k]) > 0.1 for k in range(4)) == 1:
                gd.line([pts[i], pts[j]], fill=(*accent, 230) if (i + j) % 2 == 0 else (*secondary, 225), width=3)

    n_rays = 8 + (seed_idx % 3) * 4
    for i in range(n_rays):
        a = (2 * math.pi * i) / n_rays + seed_idx * 0.2
        r_len = rad * (0.82 if i % 2 == 0 else 0.48)
        gd.line([(cx, cy), (cx + math.cos(a) * r_len, cy + math.sin(a) * r_len)], fill=(*secondary, 150), width=2)
    gd.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(255, 252, 235, 240), outline=(*accent, 255), width=3)


def render_single_card(out_png, numeral, name, subtitle, accent, secondary, seed_idx, is_back=False):
    W, H = 560, 920
    accent = tuple(accent)
    secondary = tuple(secondary)
    xs = np.linspace(-1.6, 1.6, W // 4, dtype=np.float32)
    ys = np.linspace(-2.4, 2.4, H // 4, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys)
    R = np.sqrt(X * X + (Y + 0.15) ** 2) + 1e-5
    ang = np.arctan2(Y + 0.15, X)
    neb = (np.sin(X * 2.4 + seed_idx) + np.cos(Y * 2.1 - seed_idx * 0.7) + np.sin(R * 4.5 + ang * 2.0)) / 3.0
    halo = np.exp(-R * 1.15) * (0.55 + 0.45 * np.cos(R * 6.0 - seed_idx))

    r_ch = np.clip(6 + 22 * (neb * 0.5 + 0.5) + accent[0] * 0.36 * halo + secondary[0] * 0.18 * halo, 0, 255)
    g_ch = np.clip(9 + 28 * (neb * 0.5 + 0.5) + accent[1] * 0.36 * halo + secondary[1] * 0.18 * halo, 0, 255)
    b_ch = np.clip(22 + 48 * (neb * 0.5 + 0.5) + accent[2] * 0.36 * halo + secondary[2] * 0.18 * halo, 0, 255)
    bg = np.stack([r_ch, g_ch, b_ch], axis=-1).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")

    rng = random.Random(1000 + seed_idx * 97)
    sd = ImageDraw.Draw(img)
    for _ in range(95):
        sx, sy = rng.randint(26, W - 26), rng.randint(26, H - 26)
        sr = rng.choice([1, 1, 2])
        sd.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(240, 248, 255, rng.randint(110, 230)))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    _draw_sacred_geometry(gd, W * 0.5, H * (0.50 if is_back else 0.45), 185.0, accent, secondary, seed_idx)
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(radius=7)))
    img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([14, 14, W - 14, H - 14], radius=28, outline=(250, 204, 21, 245), width=5)
    d.rounded_rectangle([28, 28, W - 28, H - 28], radius=20, outline=(*accent, 210), width=2)
    for cx0, cy0 in ((46, 46), (W - 46, 46), (46, H - 46), (W - 46, H - 46)):
        d.polygon([(cx0, cy0 - 12), (cx0 + 12, cy0), (cx0, cy0 + 12), (cx0 - 12, cy0)], fill=(250, 204, 21, 235))

    if is_back:
        f_top = load_font(30, serif=True)
        f_sub = load_font(20, serif=False)
        for text, y_pos, fnt, col in (
            ("ORACLE SYSTEMS // 5D", 78, f_top, (250, 204, 21, 255)),
            ("SOVEREIGN QUANTUM TAROT", H - 118, f_sub, (56, 228, 255, 245)),
        ):
            tw = d.textbbox((0, 0), text, font=fnt)[2]
            d.text(((W - tw) // 2, y_pos), text, font=fnt, fill=col)
    else:
        f_num = load_font(34, serif=True)
        nw = d.textbbox((0, 0), numeral, font=f_num)[2]
        d.rounded_rectangle([W // 2 - 58, 48, W // 2 + 58, 102], radius=18, fill=(6, 11, 26, 220), outline=(250, 204, 21, 235), width=2)
        d.text(((W - nw) // 2, 56), numeral, font=f_num, fill=(250, 204, 21, 255))

        d.rounded_rectangle([38, H - 196, W - 38, H - 44], radius=16, fill=(5, 9, 22, 230), outline=(*accent, 215), width=2)
        f_name = load_font(40 if len(name) <= 13 else 33, serif=True)
        f_sub = load_font(21, serif=False)
        tw1 = d.textbbox((0, 0), name, font=f_name)[2]
        tw2 = d.textbbox((0, 0), subtitle, font=f_sub)[2]
        d.text(((W - tw1) // 2, H - 172), name, font=f_name, fill=(250, 204, 21, 255))
        d.line([(96, H - 114), (W - 96, H - 114)], fill=(*accent, 180), width=2)
        d.text(((W - tw2) // 2, H - 96), subtitle, font=f_sub, fill=(224, 242, 254, 245))

    img.convert("RGB").save(out_png, "PNG", optimize=True)


def render_holographic_card_deck():
    cdir = os.path.join(PDIR, "static", "cards")
    os.makedirs(cdir, exist_ok=True)
    render_single_card(os.path.join(cdir, "card_back.png"), "", "", "", (56, 228, 255), (250, 204, 21), 0, is_back=True)
    for idx, card in enumerate(ARCANA_DECK, 1):
        render_single_card(
            os.path.join(cdir, f"{card['id']}.png"),
            card["numeral"],
            card["name"],
            card["subtitle"],
            card["accent"],
            card["secondary"],
            idx,
            is_back=False,
        )
    print(f"[CARDS PASS] Rendered {len(ARCANA_DECK) + 1} ultra-HD gold-foil holographic Tarot cards -> {cdir}")


def build_hook_code(app_var):
    deck_json = json.dumps(ARCANA_DECK)
    tpl = """
# === ORACLE_4D_STOREFRONT_HOOK_START ===
_ORACLE_ARCANA_DECK = __DECK_JSON__

@__APP_VAR__.before_request
def _oracle_handle_fast_cash_tiers():
    try:
        from flask import request as _req, redirect as _redir, jsonify as _jfy, send_from_directory as _sfd
        import datetime as _dt, hashlib as _hl, json as _j, os as _o, random as _rnd, sqlite3 as _sq, sys as _sy
        base_dir = _o.path.dirname(_o.path.abspath(__file__))

        if _req.path in ("/static/omega_5d_engine.js", "/static/omega_5d_cards.js"):
            fname = _req.path.rsplit("/", 1)[-1]
            return _sfd(_o.path.join(base_dir, "static"), fname, mimetype="application/javascript")
        if _req.path.startswith("/static/cards/"):
            fname = _o.path.basename(_req.path)
            return _sfd(_o.path.join(base_dir, "static", "cards"), fname, mimetype="image/png")
        if _req.path.startswith("/static/audio/"):
            fname = _o.path.basename(_req.path)
            return _sfd(_o.path.join(base_dir, "static", "audio"), fname, mimetype="audio/mpeg")

        if _req.path == "/api/draw-spread":
            focus = (_req.args.get("focus") or "financial breakthrough and sovereign alignment").strip()[:80]
            drawn = _rnd.sample(_ORACLE_ARCANA_DECK, 3)
            spoken = (
                "Welcome to the Oracle Systems Five-D Sanctuary. Focusing now on " + focus + ". "
                "In your Past Shift, " + drawn[0]["name"] + " appears: " + drawn[0]["meaning"] + " "
                "In your Present Portal, " + drawn[1]["name"] + " activates: " + drawn[1]["meaning"] + " "
                "And in your Future Windfall, " + drawn[2]["name"] + " seals the trajectory: " + drawn[2]["meaning"] + " "
                "Claim your personalized Four-D Aura video or join the Member Vault below to lock in this transmission."
            )
            return _jfy({"cards": drawn, "focus": focus, "spoken_script": spoken})

        if _req.path == "/api/speak-reading" and _req.method == "POST":
            data = _req.get_json(silent=True) or {}
            txt = (data.get("text") or "").strip()[:900]
            if not txt:
                return _jfy({"error": "No text provided"}), 400
            h = _hl.md5(txt.encode("utf-8")).hexdigest()[:12]
            fname = "reading_" + h + ".mp3"
            aud_dir = _o.path.join(base_dir, "static", "audio")
            _o.makedirs(aud_dir, exist_ok=True)
            out_mp3 = _o.path.join(aud_dir, fname)
            eng = "Cached Studio Neural Voice"
            if not _o.path.exists(out_mp3):
                _sy.path.insert(0, _o.path.join(base_dir, "Modules"))
                from sovereign_neural_voice import synthesize_cinematic_voice
                eng = synthesize_cinematic_voice(txt, out_mp3, with_432hz_bed=True, pdir=base_dir)
            return _jfy({"audio_url": "/static/audio/" + fname, "engine": eng})

        if _req.path == "/api/live-pulse":
            clicks, views = 0, 0
            udb = _o.path.join(base_dir, "data", "utm_analytics.db")
            if _o.path.exists(udb):
                try:
                    c = _sq.connect(udb); clicks = int(c.execute("SELECT COUNT(*) FROM utm_clicks").fetchone()[0]); c.close()
                except Exception: pass
            ya = _o.path.join(base_dir, "data", "youtube_analytics.json")
            if _o.path.exists(ya):
                try: views = int((_j.load(open(ya, "r", encoding="utf-8")).get("totals") or {}).get("views", 0))
                except Exception: pass
            return _jfy({"vault_videos": 104, "utm_clicks": clicks, "yt_views": views, "status": "LIVE"})

        if _req.path in ("/go/assetpack15", "/go/vaultsub15"):
            tier_key = _req.path.rsplit("/", 1)[-1]
            tpath = _o.path.join(base_dir, "config", "stripe_new_tiers.json")
            target = "https://buy.stripe.com/eVq6oHgmt0Ex1OUfmZcQU05" if tier_key == "assetpack15" else "https://buy.stripe.com/aFa3cv3zH1IB65adeRcQU06"
            if _o.path.exists(tpath):
                td = _j.load(open(tpath, "r", encoding="utf-8"))
                if td.get(tier_key): target = td[tier_key]
            udb = _o.path.join(base_dir, "data", "utm_analytics.db")
            if _o.path.exists(udb):
                try:
                    c = _sq.connect(udb)
                    cols = [r[1] for r in c.execute("PRAGMA table_info(utm_clicks)").fetchall()]
                    vals_map = {
                        "tier": tier_key,
                        "utm_source": _req.args.get("utm_source", "store_hero"),
                        "utm_medium": _req.args.get("utm_medium", "card"),
                        "utm_campaign": _req.args.get("utm_campaign", "omega_5d_v17"),
                        "target_url": target,
                        "ip": _req.remote_addr or "",
                        "user_agent": (_req.headers.get("User-Agent") or "")[:200],
                        "timestamp_utc": _dt.datetime.utcnow().isoformat() + "Z",
                        "created_utc": _dt.datetime.utcnow().isoformat() + "Z",
                        "clicked_at": _dt.datetime.utcnow().isoformat() + "Z",
                    }
                    use_cols = [col for col in cols if col in vals_map]
                    if use_cols:
                        q = "INSERT INTO utm_clicks (" + ",".join(use_cols) + ") VALUES (" + ",".join(["?"] * len(use_cols)) + ")"
                        c.execute(q, [vals_map[col] for col in use_cols]); c.commit()
                    c.close()
                except Exception: pass
            return _redir(target, code=302)
    except Exception:
        pass


@__APP_VAR__.after_request
def _oracle_enhance_4d_store_and_portal(resp):
    try:
        from flask import request as _req
        import re as _re
        ct = (resp.content_type or "").lower()
        if resp.status_code != 200 or "text/html" not in ct: return resp
        if _req.path not in ("/store", "/portal", "/personalize"): return resp
        body = resp.get_data(as_text=True)

        spread_html = (
            '<style>'
            '.holo-stage{max-width:1180px;margin:20px auto 26px auto;padding:28px 24px;border-radius:18px;backdrop-filter:blur(12px);'
            'background:radial-gradient(circle at 50% 0%,rgba(250,204,21,0.16),transparent 55%),linear-gradient(135deg,rgba(5,9,24,0.92),rgba(11,18,38,0.88));'
            'border:1.5px solid rgba(250,204,21,0.52);box-shadow:0 0 55px rgba(56,189,248,0.22);text-align:center;position:relative;z-index:2;}'
            '.holo-spread-row{display:flex;flex-wrap:wrap;justify-content:center;gap:26px;margin:22px 0;perspective:1400px;}'
            '.holo-slot{width:248px;text-align:center;}'
            '.holo-card{width:248px;height:405px;cursor:pointer;position:relative;transform-style:preserve-3d;}'
            '.holo-card-inner{width:100%;height:100%;position:relative;transform-style:preserve-3d;transition:transform 0.85s cubic-bezier(.2,.8,.2,1);border-radius:16px;}'
            '.holo-face{position:absolute;inset:0;backface-visibility:hidden;border-radius:16px;overflow:hidden;border:1.5px solid rgba(250,204,21,0.75);box-shadow:0 16px 40px rgba(0,0,0,0.65),0 0 24px rgba(56,189,248,0.28);}'
            '.holo-face img{width:100%;height:100%;object-fit:cover;display:block;}'
            '.holo-face.front{transform:rotateY(180deg);}'
            '.holo-face::after{content:"";position:absolute;inset:0;pointer-events:none;'
            'background:radial-gradient(circle at var(--mx,50%) var(--my,50%),rgba(255,255,255,0.30),rgba(56,189,248,0.10) 32%,transparent 65%);mix-blend-mode:screen;}'
            '.holo-pos-tag{margin-top:10px;font-size:11px;font-weight:800;letter-spacing:1.6px;color:#38bdf8;text-transform:uppercase;}'
            '.holo-card-meaning{margin-top:5px;font-size:12px;color:#cbd5e1;line-height:1.4;min-height:48px;}'
            '.holo-controls{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin-top:8px;}'
            '.holo-input{background:#050814;color:#f8fafc;border:1px solid #38bdf8;border-radius:8px;padding:10px 14px;width:300px;font-size:13px;}'
            '.holo-btn{cursor:pointer;padding:11px 22px;border:none;border-radius:8px;font-weight:800;font-size:14px;color:#050814;'
            'background:linear-gradient(90deg,#facc15,#38bdf8,#c084fc);box-shadow:0 0 24px rgba(250,204,21,0.35);}'
            '</style>'
            '<section id="oracle-holo-spread" class="holo-stage">'
            '<div style="color:#facc15;font-size:11px;letter-spacing:2.4px;font-weight:800;">LIVE INTERACTIVE 5D HOLOGRAPHIC TAROT SANCTUARY // STUDIO NEURAL VOICE</div>'
            '<h2 style="margin:8px 0 6px 0;font-size:28px;color:#f8fafc;">Flip Your 3-Card Gilded-Obsidian Quantum Spread</h2>'
            '<p style="color:#94a3b8;font-size:14px;margin:0 0 14px 0;">Hover to tilt the holographic gold foil in 3D, enter your focus below, and click Draw to reveal all 3 cards with live Studio Neural Voice + 432Hz soundscape.</p>'
            '<div class="holo-controls">'
            '<input id="holo-focus-input" class="holo-input" placeholder="Enter your focus (e.g. financial windfall, breakthrough)...">'
            '<button id="holo-draw-btn" class="holo-btn" onclick="oracleDrawSpread()">Channel My 3-Card 5D Spread (With Studio Voice)</button>'
            '</div>'
            '<div id="holo-voice-status" style="margin-top:10px;font-size:12px;color:#6ee7b7;font-weight:700;">Ready: Click any card or press Channel Spread to activate live Studio Neural Voice.</div>'
            '<div class="holo-spread-row">'
            '<div class="holo-slot"><div class="holo-card"><div class="holo-card-inner"><div class="holo-face back"><img src="/static/cards/card_back.png" alt="5D Back"></div><div class="holo-face front"><img class="holo-front-img" src="/static/cards/the_magician.png" alt="Card 1"></div></div></div><div class="holo-pos-tag">I. PAST SHIFT</div><div class="holo-card-meaning">Click to reveal your foundation card...</div></div>'
            '<div class="holo-slot"><div class="holo-card"><div class="holo-card-inner"><div class="holo-face back"><img src="/static/cards/card_back.png" alt="5D Back"></div><div class="holo-face front"><img class="holo-front-img" src="/static/cards/the_star.png" alt="Card 2"></div></div></div><div class="holo-pos-tag">II. PRESENT PORTAL</div><div class="holo-card-meaning">Click to reveal your active frequency...</div></div>'
            '<div class="holo-slot"><div class="holo-card"><div class="holo-card-inner"><div class="holo-face back"><img src="/static/cards/card_back.png" alt="5D Back"></div><div class="holo-face front"><img class="holo-front-img" src="/static/cards/wheel_of_fortune.png" alt="Card 3"></div></div></div><div class="holo-pos-tag">III. FUTURE WINDFALL</div><div class="holo-card-meaning">Click to reveal your incoming outcome...</div></div>'
            '</div>'
            '<div id="holo-reading-box" style="display:none;max-width:860px;margin:12px auto 0 auto;padding:18px;border-radius:12px;background:rgba(5,8,20,0.88);border:1px solid rgba(56,189,248,0.45);text-align:left;">'
            '<div style="font-size:11px;color:#38bdf8;font-weight:800;letter-spacing:1.6px;margin-bottom:6px;">LIVE STUDIO NEURAL VOICE TRANSCRIPT</div>'
            '<p id="holo-reading-text" style="color:#e2e8f0;font-size:14px;line-height:1.55;margin:0 0 12px 0;"></p>'
            '<audio id="holo-audio-player" controls style="width:100%;display:none;margin-bottom:12px;"></audio>'
            '<div style="text-align:center;"><a href="/go/auravideo49?utm_source=holo_spread&utm_medium=cta&utm_campaign=live_spread" style="display:inline-block;padding:11px 20px;border-radius:8px;background:linear-gradient(90deg,#facc15,#38bdf8);color:#050814;font-weight:800;text-decoration:none;margin:4px;">Lock In Custom 4D Video Reading ($49)</a>'
            '<a href="/go/assetpack15?utm_source=holo_spread&utm_medium=cta&utm_campaign=live_spread" style="display:inline-block;padding:11px 20px;border-radius:8px;background:#059669;color:#fff;font-weight:800;text-decoration:none;margin:4px;">Grab $15 4D Creator Pack</a></div>'
            '</div></section><script src="/static/omega_5d_cards.js"></script>'
        )

        if _req.path == "/store" and "oracle-4d-hero" not in body:
            hero = (
                '<style>'
                'body{background:#040712 !important;color:#e2e8f0 !important;font-family:"Segoe UI",system-ui,sans-serif !important;position:relative;}'
                'body > *:not(#omega-5d-canvas){position:relative;z-index:2;}'
                '#oracle-4d-hero{max-width:1180px;margin:22px auto 28px auto;padding:30px 26px;backdrop-filter:blur(10px);'
                'background:linear-gradient(135deg,rgba(7,13,31,0.86) 0%,rgba(15,23,42,0.82) 55%,rgba(9,19,38,0.88) 100%);'
                'border:1px solid rgba(56,189,248,0.52);border-radius:16px;box-shadow:0 0 48px rgba(14,165,233,0.24),inset 0 0 24px rgba(250,204,21,0.06);}'
                '.o4d-pulse{display:inline-block;padding:6px 12px;border-radius:999px;background:rgba(16,185,129,0.14);border:1px solid rgba(16,185,129,0.45);color:#6ee7b7;font-size:11px;font-weight:700;letter-spacing:1.4px;margin-bottom:10px;}'
                '.o4d-kicker{color:#38bdf8;font-size:11px;letter-spacing:2.2px;font-weight:700;text-transform:uppercase;}'
                '.o4d-title{margin:8px 0 10px 0;font-size:34px;line-height:1.15;background:linear-gradient(90deg,#facc15,#38bdf8,#c084fc,#fef08a);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}'
                '.o4d-sub{color:#cbd5e1;font-size:15px;max-width:860px;margin:0 0 22px 0;line-height:1.5;}'
                '.o4d-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:15px;}'
                '.o4d-card{background:rgba(10,16,34,0.92);border:1px solid rgba(250,204,21,0.32);border-radius:12px;padding:18px;display:flex;flex-direction:column;justify-content:space-between;transition:transform 0.2s ease,box-shadow 0.2s ease;}'
                '.o4d-card:hover{transform:translateY(-4px);box-shadow:0 10px 30px rgba(56,189,248,0.28);}'
                '.o4d-card.featured{border:1.5px solid #38bdf8;box-shadow:0 0 26px rgba(56,189,248,0.28);}'
                '.o4d-badge{display:inline-block;font-size:10px;font-weight:800;padding:3px 8px;border-radius:4px;background:#facc15;color:#050814;margin-bottom:6px;letter-spacing:1px;}'
                '.o4d-price{font-size:26px;font-weight:800;color:#facc15;margin:4px 0;}'
                '.o4d-anchor{font-size:12px;color:#64748b;text-decoration:line-through;margin-left:6px;font-weight:500;}'
                '.o4d-desc{font-size:13px;color:#94a3b8;margin:6px 0 14px 0;line-height:1.45;}'
                '.o4d-btn{display:block;text-align:center;padding:11px 14px;border-radius:8px;font-weight:800;text-decoration:none;color:#050814;background:linear-gradient(90deg,#facc15,#38bdf8);letter-spacing:0.4px;}'
                '.o4d-btn.alt{background:linear-gradient(90deg,#0284c7,#059669);color:#f8fafc;}'
                '.o4d-ref{margin-top:20px;padding:16px 18px;border-radius:12px;background:rgba(15,23,42,0.88);border:1px dashed rgba(250,204,21,0.55);display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;}'
                '</style>'
                '<section id="oracle-4d-hero">'
                '<div id="omega-live-pulse" class="o4d-pulse">LIVE TELEMETRY: 104 4D ASSETS RENDERED  |  STRIPE-VERIFIED INSTANT FULFILLMENT ACTIVE</div>'
                '<div class="o4d-kicker">ORACLE SYSTEMS LLC // INTERACTIVE 5D PENTERACT &amp; HOLOGRAPHIC TAROT ENGINE</div>'
                '<h1 class="o4d-title">Step Into Sovereign 4D/5D Media, Custom Aura Readings &amp; Autonomous AI Compute</h1>'
                '<p class="o4d-sub">Move your cursor to rotate the 5D hypercube field, draw your live 3-card holographic Tarot spread right below, or lock in instant Stripe-verified fulfillment.</p>'
                '<div class="o4d-grid">'
                '<div class="o4d-card featured"><div><span class="o4d-badge">FASTEST START</span><div class="o4d-kicker">CREATOR ASSET PACK</div><div class="o4d-price">$15<span class="o4d-anchor">$49 value</span></div>'
                '<p class="o4d-desc">Instant commercial-use ZIP: seamless 16:9 + 9:16 4D Tesseract/Mobius loops &amp; 3D templates for YouTube, TikTok &amp; OBS.</p></div>'
                '<a class="o4d-btn" href="/go/assetpack15?utm_source=store_hero&utm_medium=card&utm_campaign=omega_v17">Unlock Instant Pack ($15)</a></div>'
                '<div class="o4d-card featured"><div><span class="o4d-badge">RECURRING VAULT</span><div class="o4d-kicker">SOVEREIGN MEMBER VAULT</div><div class="o4d-price">$15/mo<span class="o4d-anchor">$39/mo</span></div>'
                '<p class="o4d-desc">Unlimited 30-min 4D transmissions, ad-free 432Hz harmonic downloads, early drops &amp; priority member upgrades.</p></div>'
                '<a class="o4d-btn" href="/go/vaultsub15?utm_source=store_hero&utm_medium=card&utm_campaign=omega_v17">Join 4D Vault ($15/mo)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">TIER 1 // BLUEPRINT</div><div class="o4d-price">$29</div>'
                '<p class="o4d-desc">Complete 52-Week Collective Reading &amp; Media Blueprint with immediate portal access and monetization schedules.</p></div>'
                '<a class="o4d-btn" href="/go/tier29?utm_source=store_hero&utm_medium=card&utm_campaign=omega_v17">Unlock Blueprint ($29)</a></div>'
                '<div class="o4d-card featured"><div><span class="o4d-badge">MOST POPULAR</span><div class="o4d-kicker">PERSONALIZED 4D AURA</div><div class="o4d-price">$49<span class="o4d-anchor">$129 value</span></div>'
                '<p class="o4d-desc">Bespoke 4D Holographic Card Spread + Studio Neural Voice Reading MP4 custom-rendered with your name &amp; focus.</p></div>'
                '<a class="o4d-btn" href="/go/auravideo49?utm_source=store_hero&utm_medium=card&utm_campaign=omega_v17">Claim Custom 4D Aura ($49)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">TURNKEY CREATOR STACK</div><div class="o4d-price">$1,500</div>'
                '<p class="o4d-desc">Full Oracle Systems Storefront Bundle: autonomous 52-week 4D pipeline, Stripe webhook automation &amp; B2B CRM.</p></div>'
                '<a class="o4d-btn alt" href="/go/fullstorefront?utm_source=store_hero&utm_medium=card&utm_campaign=omega_v17">Deploy Full Stack ($1,500)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">ENTERPRISE DEDICATED NODE</div><div class="o4d-price">$49,999</div>'
                '<p class="o4d-desc">Dedicated turnkey Pro_Node AI compute infrastructure for agencies &amp; studios (50% ACH Milestone 1 deposit).</p></div>'
                '<a class="o4d-btn alt" href="/go/pro_node?utm_source=store_hero&utm_medium=card&utm_campaign=omega_v17">Reserve Pro_Node ($49,999)</a></div>'
                '</div>'
                '<div class="o4d-ref">'
                '<div><strong style="color:#facc15;">Share the 5D Portal &amp; Unlock Bonus Loops:</strong> <span style="color:#cbd5e1;font-size:13px;">Send your personal creator link to 2 friends or post it on X/TikTok.</span></div>'
                '<div style="display:flex;gap:8px;align-items:center;"><input id="omega-ref-url" readonly value="Click Copy to generate your tracked referral link" style="background:#050814;color:#38bdf8;border:1px solid #334155;border-radius:6px;padding:7px 10px;width:270px;font-size:12px;">'
                '<button id="omega-ref-btn" onclick="omegaCopyRef()" style="cursor:pointer;padding:8px 14px;border:none;border-radius:6px;background:linear-gradient(90deg,#facc15,#38bdf8);color:#050814;font-weight:800;font-size:12px;">Copy Referral Link</button></div>'
                '</div></section><script src="/static/omega_5d_engine.js"></script>'
            ) + spread_html
            if _re.search(r'<body[^>]*>', body, flags=_re.IGNORECASE):
                body = _re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + hero, body, count=1, flags=_re.IGNORECASE)
            else: body = hero + body
            resp.set_data(body)

        if _req.path == "/personalize" and "oracle-holo-spread" not in body:
            if _re.search(r'</body>', body, flags=_re.IGNORECASE):
                body = _re.sub(r'</body>', spread_html + '<script src="/static/omega_5d_engine.js"></script></body>', body, count=1, flags=_re.IGNORECASE)
            else: body += spread_html
            resp.set_data(body)

        if _req.path == "/portal" and "oracle-portal-upsell" not in body and "</body>" in body.lower():
            banner = (
                '<div id="oracle-portal-upsell" style="position:relative;z-index:2;max-width:820px;margin:24px auto;padding:24px;'
                'background:linear-gradient(135deg,rgba(7,13,31,0.94),rgba(17,24,39,0.94));border:1.5px solid #f59e0b;border-radius:14px;'
                'box-shadow:0 0 32px rgba(245,158,11,0.22);font-family:sans-serif;color:#f8fafc;text-align:center;">'
                '<div style="color:#38bdf8;font-size:12px;letter-spacing:2px;font-weight:bold;">VERIFIED MEMBER ASCENSION // ORACLE SYSTEMS LLC</div>'
                '<h3 style="margin:8px 0;color:#facc15;">Scale Your Stack: $15/mo Vault, $1,500 Full Bundle, or Dedicated Pro_Node</h3>'
                '<a href="/go/vaultsub15?utm_source=portal_upsell&utm_medium=banner&utm_campaign=omega_v17" target="_blank" rel="noopener" style="display:inline-block;margin:6px;padding:10px 16px;background:#f59e0b;color:#050814;text-decoration:none;border-radius:7px;font-weight:bold;">Join 4D Vault ($15/mo)</a>'
                '<a href="/go/fullstorefront?utm_source=portal_upsell&utm_medium=banner&utm_campaign=omega_v17" target="_blank" rel="noopener" style="display:inline-block;margin:6px;padding:10px 16px;background:#059669;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;">Full Storefront ($1,500)</a>'
                '<a href="/go/pro_node?utm_source=portal_upsell&utm_medium=banner&utm_campaign=omega_v17" target="_blank" rel="noopener" style="display:inline-block;margin:6px;padding:10px 16px;background:#0284c7;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;">Pro_Node ($49,999)</a>'
                '</div><script src="/static/omega_5d_engine.js"></script></body>'
            )
            body = _re.sub(r'</body>', banner, body, count=1, flags=_re.IGNORECASE)
            resp.set_data(body)
    except Exception:
        pass
    return resp
# === ORACLE_4D_STOREFRONT_HOOK_END ===
"""
    return tpl.replace("__APP_VAR__", app_var).replace("__DECK_JSON__", deck_json)


def deploy_5d_card_spread_ui():
    static_dir = os.path.join(PDIR, "static")
    os.makedirs(static_dir, exist_ok=True)
    os.makedirs(os.path.join(static_dir, "audio"), exist_ok=True)

    cards_js = """(function(){
  var POS = ["I. PAST SHIFT", "II. PRESENT PORTAL", "III. FUTURE WINDFALL"];
  var lastReadingText = "";
  var currentAudio = null;

  function applyTilt(el) {
    el.addEventListener("mousemove", function(e){
      var r = el.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width;
      var y = (e.clientY - r.top) / r.height;
      var rx = (0.5 - y) * 20;
      var ry = (x - 0.5) * 24;
      var inner = el.querySelector(".holo-card-inner");
      var flip = el.classList.contains("flipped") ? 180 : 0;
      if (inner) inner.style.transform = "rotateY(" + (flip + ry) + "deg) rotateX(" + rx + "deg)";
      el.style.setProperty("--mx", (x * 100).toFixed(1) + "%");
      el.style.setProperty("--my", (y * 100).toFixed(1) + "%");
    });
    el.addEventListener("mouseleave", function(){
      var inner = el.querySelector(".holo-card-inner");
      var flip = el.classList.contains("flipped") ? 180 : 0;
      if (inner) inner.style.transform = "rotateY(" + flip + "deg) rotateX(0deg)";
    });
  }

  function wireCards(){
    var cards = document.querySelectorAll(".holo-card");
    cards.forEach(function(c){
      applyTilt(c);
      c.addEventListener("click", function(){
        if (!c.classList.contains("flipped")) window.oracleDrawSpread();
      });
    });
  }

  window.oracleDrawSpread = function(){
    var btn = document.getElementById("holo-draw-btn");
    var status = document.getElementById("holo-voice-status");
    var box = document.getElementById("holo-reading-box");
    var focusEl = document.getElementById("holo-focus-input");
    var focus = focusEl ? focusEl.value.trim() : "";
    if (btn) btn.textContent = "Channeling 5D Quantum Spread...";
    if (status) status.textContent = "Drawing 3 Major Arcana cards & mastering Studio Neural Voice...";

    fetch("/api/draw-spread?focus=" + encodeURIComponent(focus))
      .then(function(r){ return r.json(); })
      .then(function(data){
        var cards = document.querySelectorAll(".holo-card");
        data.cards.forEach(function(card, idx){
          var el = cards[idx];
          if (!el) return;
          var img = el.querySelector(".holo-front-img");
          var lbl = el.querySelector(".holo-pos-tag");
          var cap = el.querySelector(".holo-card-meaning");
          if (img) img.src = "/static/cards/" + card.id + ".png";
          if (lbl) lbl.textContent = POS[idx] + " // " + card.name;
          if (cap) cap.textContent = card.meaning;
          el.classList.remove("flipped");
          setTimeout(function(){
            el.classList.add("flipped");
            var inner = el.querySelector(".holo-card-inner");
            if (inner) inner.style.transform = "rotateY(180deg)";
          }, 180 + idx * 340);
        });

        lastReadingText = data.spoken_script;
        if (box) {
          box.style.display = "block";
          document.getElementById("holo-reading-text").textContent = data.spoken_script;
        }
        if (btn) btn.textContent = "Draw Fresh 3-Card 5D Spread";
        window.oraclePlayVoice(data.spoken_script);
      })
      .catch(function(err){
        if (btn) btn.textContent = "Channel My 3-Card 5D Spread";
        if (status) status.textContent = "Spread error: " + err;
      });
  };

  window.oraclePlayVoice = function(textToSpeak){
    var txt = textToSpeak || lastReadingText;
    if (!txt) return;
    var status = document.getElementById("holo-voice-status");
    if (status) status.textContent = "Synthesizing Studio Neural Voice + 432Hz Harmonic Bed...";
    fetch("/api/speak-reading", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text: txt})
    })
      .then(function(r){ return r.json(); })
      .then(function(res){
        if (res.audio_url) {
          if (currentAudio) { currentAudio.pause(); }
          currentAudio = new Audio(res.audio_url);
          var player = document.getElementById("holo-audio-player");
          if (player) { player.src = res.audio_url; player.style.display = "block"; }
          currentAudio.play().catch(function(){});
          if (status) status.textContent = "LIVE VOICE ACTIVE: " + (res.engine || "Studio Neural Voice") + " + 432Hz Soundscape";
        } else {
          if (status) status.textContent = "Audio ready: " + (res.error || "click play");
        }
      })
      .catch(function(e){
        if (status) status.textContent = "Voice note: " + e;
      });
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wireCards);
  else wireCards();
})();
"""
    open(os.path.join(static_dir, "omega_5d_cards.js"), "w", encoding="utf-8", newline="").write(cards_js)

    dp = os.path.join(PDIR, "sovereign_daemon.py")
    bak_dir = os.path.join(PDIR, "backups", "phase17_cards_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(bak_dir, exist_ok=True)
    shutil.copy2(dp, os.path.join(bak_dir, "sovereign_daemon.py.bak"))

    src = open(dp, "r", encoding="utf-8").read()
    src = re.sub(r"\r?\n# === ORACLE_4D_STOREFRONT_HOOK_START ===.*?# === ORACLE_4D_STOREFRONT_HOOK_END ===\r?\n?", "\n", src, flags=re.DOTALL)
    m_app = re.search(r"(?m)^([A-Za-z_]\w*)\s*=\s*Flask\s*\(", src)
    app_var = m_app.group(1) if m_app else "app"

    hook = build_hook_code(app_var)
    m_main = re.search(r'(?m)^if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src)
    src = (src[:m_main.start()] + "\n" + hook + "\n" + src[m_main.start():]) if m_main else (src.rstrip() + "\n" + hook + "\n")
    open(dp, "w", encoding="utf-8", newline="").write(src)
    py_compile.compile(dp, doraise=True)
    print("[UI PASS] Upgraded /store + /personalize with Interactive 5D Holographic Card Spread & Studio Neural Voice API!")


def upgrade_all_104_thumbnails():
    tdir = os.path.join(PDIR, "Content_Vault_4D_Thumbnails")
    cdir = os.path.join(PDIR, "static", "cards")
    if not os.path.exists(tdir):
        print("[THUMBS] Skipped: Content_Vault_4D_Thumbnails not found.")
        return

    card_imgs = [Image.open(os.path.join(cdir, f"{c['id']}.png")).convert("RGBA").resize((246, 404), Image.Resampling.LANCZOS) for c in ARCANA_DECK]
    thumbs = sorted(glob.glob(os.path.join(tdir, "*_3D_Thumb.jpg")))
    if not thumbs:
        print("[THUMBS] No *_3D_Thumb.jpg files found.")
        return

    W, H = 1280, 720
    xs = np.linspace(-2.2, 2.2, W // 4, dtype=np.float32)
    ys = np.linspace(-1.3, 1.3, H // 4, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys)
    R = np.sqrt(X * X + Y * Y) + 1e-5
    ang = np.arctan2(Y, X)
    neb = (np.sin(X * 2.3) + np.cos(Y * 2.5) + np.sin(R * 5.2 + ang * 2.0)) / 3.0
    vort = np.exp(-R * 1.0) * (0.55 + 0.45 * np.sin(R * 7.0 + ang * 2.0))
    rc = np.clip(8 + 26 * (neb * 0.5 + 0.5) + 125 * vort, 0, 255)
    gc = np.clip(14 + 62 * (neb * 0.5 + 0.5) + 140 * vort, 0, 255)
    bc = np.clip(34 + 125 * (neb * 0.5 + 0.5) + 110 * vort, 0, 255)
    base_bg = Image.fromarray(np.stack([rc, gc, bc], axis=-1).astype(np.uint8), mode="RGB").resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")

    f_kicker = load_font(26, serif=False)
    f_big = load_font(56, serif=True)
    f_sub = load_font(28, serif=False)

    for idx, tp in enumerate(thumbs):
        fname = os.path.basename(tp).replace("_3D_Thumb.jpg", "")
        clean_title = re.sub(r"^(Short|Week)_\d+_", "", fname).replace("_", " ").upper()[:28]
        is_short = fname.startswith("Short_")
        im = base_bg.copy()

        chosen = [card_imgs[(idx + k * 2) % len(card_imgs)] for k in range(3)]
        placements = [(-14, 620, 128), (12, 920, 124), (0, 770, 92)]
        for ci, (deg, px, py) in zip(chosen, placements):
            rot_c = ci.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
            sh = Image.new("RGBA", rot_c.size, (0, 0, 0, 0))
            sh.paste((56, 228, 255, 110), mask=rot_c.split()[3])
            sh = sh.filter(ImageFilter.GaussianBlur(radius=10))
            im.alpha_composite(sh, (px - 6, py + 6))
            im.alpha_composite(rot_c, (px, py))

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle([32, 86, 595, 628], radius=24, fill=(5, 9, 22, 205), outline=(250, 204, 21, 215), width=3)
        im = Image.alpha_composite(im, ov)
        d = ImageDraw.Draw(im)

        tag = "5D QUANTUM SHORT // 3-CARD SPREAD" if is_short else "5D FULL TRANSMISSION // 3-CARD SPREAD"
        d.text((62, 126), tag, font=f_kicker, fill=(56, 228, 255, 255))
        words = clean_title.split()
        line1 = " ".join(words[:2]) if words else "QUANTUM SHIFT"
        line2 = " ".join(words[2:4]) if len(words) > 2 else "PORTAL OPEN"
        for off in range(4, 0, -1):
            d.text((62 + off, 195 + off), line1, font=f_big, fill=(0, 0, 0, 230))
            d.text((62 + off, 270 + off), line2, font=f_big, fill=(0, 0, 0, 230))
        d.text((62, 195), line1, font=f_big, fill=(250, 204, 21, 255))
        d.text((62, 270), line2, font=f_big, fill=(255, 255, 255, 255))

        d.line([(62, 366), (552, 366)], fill=(56, 228, 255, 220), width=3)
        d.text((62, 396), "ORACLE SYSTEMS LLC", font=f_sub, fill=(224, 242, 254, 245))
        d.rounded_rectangle([62, 466, 520, 542], radius=14, fill=(250, 204, 21, 255))
        d.text((88, 488), "CLAIM 4D READING + 5D PACK", font=load_font(26, serif=False), fill=(5, 8, 20, 255))
        d.text((62, 574), "432HZ NEURAL VOICE // LIVE PORTAL", font=load_font(20, serif=False), fill=(110, 231, 183, 255))

        im.convert("RGB").save(tp, "JPEG", quality=92, optimize=True)

    print(f"[THUMBS PASS] Upgraded ALL {len(thumbs)} 3D Holographic Card-Spread Thumbnails -> {tdir}")


def detect_encoder():
    try:
        res = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=8, creationflags=_NO_WIN_FLAG)
        if "h264_nvenc" in res.stdout:
            t = subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=128x128:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True, timeout=8, creationflags=_NO_WIN_FLAG)
            if t.returncode == 0:
                return "h264_nvenc"
    except Exception:
        pass
    return "libx264"


def remaster_vault_videos(limit_count=3):
    from sovereign_neural_voice import synthesize_cinematic_voice

    sdir = os.path.join(PDIR, "Content_Vault_4D_Shorts")
    tdir = os.path.join(PDIR, "Content_Vault_4D_Thumbnails")
    state_p = os.path.join(PDIR, "data", "vault_v17_remaster_state.json")
    done = set(json.load(open(state_p, "r", encoding="utf-8"))) if os.path.exists(state_p) else set()

    cands = sorted(glob.glob(os.path.join(sdir, "Short_*_4D_MAX.mp4")))
    todo = [p for p in cands if os.path.basename(p) not in done]
    if limit_count > 0:
        todo = todo[:limit_count]
    if not todo:
        print(f"[VIDEOS] All {len(done)} Short videos already remastered with Studio Neural Voice + 3-Card Spread.")
        return

    enc = detect_encoder()
    remastered = 0
    for mp4 in todo:
        bname = os.path.basename(mp4)
        stem = bname.replace("_4D_MAX.mp4", "")
        thumb = os.path.join(tdir, f"{stem}_3D_Thumb.jpg")
        if not os.path.exists(thumb):
            continue
        topic = re.sub(r"^Short_\d+_", "", stem).replace("_", " ")
        drawn = random.sample(ARCANA_DECK, 3)
        script = (
            f"Pause everything and breathe in. This Five-D Quantum Transmission for {topic} found you right on time. "
            f"Card one, {drawn[0]['name']}: {drawn[0]['meaning']} "
            f"Card two, {drawn[1]['name']}: {drawn[1]['meaning']} "
            f"Card three, {drawn[2]['name']}: {drawn[2]['meaning']} "
            f"Tap the link in the description to flip your own live interactive Five-D spread and claim your custom Four-D Aura video."
        )
        tmp_aud = os.path.join(PDIR, "logs", f"_v17_{stem}.mp3")
        tmp_mp4 = mp4 + ".v17tmp.mp4"
        try:
            eng = synthesize_cinematic_voice(script, tmp_aud, with_432hz_bed=True)
            filt = (
                "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=24,format=yuv420p,fade=t=out:st=3.5:d=1[v0];"
                "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=24,format=yuv420p[v1];"
                "[v0][v1]concat=n=2:v=1:a=0[vout]"
            )
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-loop", "1", "-t", "4.5", "-i", thumb,
                "-i", mp4,
                "-i", tmp_aud,
                "-filter_complex", filt,
                "-map", "[vout]", "-map", "2:a",
                "-c:v", enc, "-pix_fmt", "yuv420p",
            ]
            cmd += (["-preset", "p4", "-b:v", "2800k"] if enc == "h264_nvenc" else ["-preset", "veryfast", "-crf", "23"])
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp_mp4]
            res = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WIN_FLAG)
            if res.returncode == 0 and os.path.exists(tmp_mp4) and os.path.getsize(tmp_mp4) > 100000:
                shutil.move(tmp_mp4, mp4)
                done.add(bname)
                remastered += 1
                print(f"[VIDEO REMASTERED] {bname} -> {eng} + 3-Card Holographic Spread Intro ({enc})")
            else:
                print(f"[VIDEO WARN] {bname}: {res.stderr[:200]}")
        except Exception as ex:
            print(f"[VIDEO WARN] {bname}: {ex}")
        finally:
            for f_rm in (tmp_aud, tmp_mp4):
                if os.path.exists(f_rm):
                    try: os.remove(f_rm)
                    except Exception: pass

    json.dump(sorted(done), open(state_p, "w", encoding="utf-8"), indent=2)
    print(f"[VIDEOS DONE] Remastered {remastered} video(s) this pass | Total Studio-Voice Vault Videos: {len(done)}")


def update_all_live_youtube_metadata():
    tok_p = os.path.join(PDIR, "config", "youtube_token.json")
    if not os.path.exists(tok_p):
        print("[YT-SYNC] Skipped: config/youtube_token.json missing.")
        return

    pub = get_public_url()
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(tok_p)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)

        ch = yt.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items") or []
        if not items:
            print("[YT-SYNC] No channel items returned.")
            return
        uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=25).execute().get("items") or []
        vids = [it["contentDetails"]["videoId"] for it in pl_items]
        if not vids:
            print("[YT-SYNC] 0 uploaded videos found on channel.")
            return

        v_resp = yt.videos().list(part="snippet", id=",".join(vids)).execute()
        updated = 0
        for v in (v_resp.get("items") or []):
            vid = v["id"]
            sn = v["snippet"]
            old_title = sn.get("title", "4D Tesseract Reading")
            cat_id = sn.get("categoryId", "22")
            desc = (
                f"{old_title}\n\n"
                "STEP INSIDE THE LIVE INTERACTIVE 5D HOLOGRAPHIC TAROT SANCTUARY:\n"
                f"-> Flip Your Free 3-Card 5D Spread + Live Storefront: {pub}/store\n"
                f"-> $15 4D Creator Asset Pack (Seamless Loops + 3D Templates): {pub}/go/assetpack15?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n"
                f"-> $15/mo Sovereign 4D Member Vault (30-Min Transmissions + 432Hz): {pub}/go/vaultsub15?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n"
                f"-> $49 Custom Personalized 4D Aura Reading (Your Name + Focus): {pub}/go/auravideo49?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n"
                f"-> $1,500 Turnkey 52-Week AI Media Stack: {pub}/go/fullstorefront?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n"
                f"-> $49,999 Dedicated Enterprise Pro_Node Compute: {pub}/go/pro_node?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n\n"
                "Comment 'I CLAIM THIS ALIGNMENT' below to lock in the frequency.\n"
                "#Shorts #4DTesseract #5DPortal #TarotReading #QuantumAlignment #OracleSystems #Abundance #432Hz"
            )
            tags = ["4D Tesseract", "5D Portal", "Tarot Reading", "Quantum Alignment", "Oracle Systems", "432Hz", "Abundance", "AI Media", "Shorts"]
            sn["description"] = desc
            sn["tags"] = tags
            sn["categoryId"] = cat_id
            try:
                yt.videos().update(part="snippet", body={"id": vid, "snippet": sn}).execute()
                updated += 1
                print(f"[YT UPDATED] https://youtu.be/{vid} -> Live 5D Store + Tracked /go/ Links Synced")
            except Exception as ex:
                print(f"[YT WARN] Video {vid}: {ex}")
        print(f"[YT-SYNC DONE] Updated live descriptions & SEO tags on {updated}/{len(vids)} published YouTube video(s)!")
    except Exception as ex:
        print(f"[YT-SYNC WARN] {ex}")


def restart_port_8000():
    dp = os.path.join(PDIR, "sovereign_daemon.py")
    ns = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, creationflags=_NO_WIN_FLAG).stdout
    pids = {ln.split()[-1] for ln in ns.splitlines() if ":8000 " in ln and "LISTENING" in ln.upper() and ln.split()[-1].isdigit()}
    for pid in pids:
        subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True, creationflags=_NO_WIN_FLAG)
    time.sleep(2)
    boot_log = open(os.path.join(PDIR, "logs", "daemon_boot.log"), "w", encoding="utf-8")
    subprocess.Popen([sys.executable, dp], cwd=PDIR, stdout=boot_log, stderr=boot_log, creationflags=0x08000000)

    ok = False
    for _ in range(10):
        time.sleep(1.5)
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/store", timeout=4) as r:
                txt = r.read().decode("utf-8", "ignore")
                if r.status == 200 and "oracle-holo-spread" in txt and "omega_5d_cards.js" in txt:
                    ok = True
                    break
        except Exception:
            pass
    print(f"[PORT 8000] Live 5D Holographic Card Spread + Studio Neural Voice API Verified: {ok}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--cards", action="store_true")
    ap.add_argument("--ui", action="store_true")
    ap.add_argument("--thumbs", action="store_true")
    ap.add_argument("--remaster-count", type=int, default=3)
    ap.add_argument("--remaster-all", action="store_true")
    ap.add_argument("--sync-youtube", action="store_true")
    args = ap.parse_args()

    if args.all or args.cards:
        render_holographic_card_deck()
    if args.all or args.ui:
        deploy_5d_card_spread_ui()
        restart_port_8000()
    if args.all or args.thumbs:
        upgrade_all_104_thumbnails()
    if args.remaster_all:
        remaster_vault_videos(limit_count=0)
    elif args.all or args.remaster_count > 0:
        remaster_vault_videos(limit_count=args.remaster_count)
    if args.all or args.sync_youtube:
        update_all_live_youtube_metadata()


if __name__ == "__main__":
    main()