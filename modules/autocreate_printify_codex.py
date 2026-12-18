import base64
import io
import json
import os
import re
import subprocess
import sys
import requests

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
    from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
ART_DIR = os.path.join(ROOT, "deliverables", "printify_art")
BASE_URL = "https://api.printify.com/v1"

CODEX_DROPS = [
    ("CDX-001", 2800, 144,  "S.T.F.U.A.M.Y.O.F.B.", "Before observation, every symbol holds infinite states."),
    ("CDX-002", 2900, 233,  "W.I.T.A.F.I.W.W.P.",   "Until a boundary folds flat ink across space."),
    ("CDX-003", 3100, 377,  "D.F.W.M.A.I.W.F.W.Y.", "Turning silent geometry into a living signal."),
    ("CDX-004", 3400, 610,  "T.M.C.H.B.A.F.E.",     "That travels through time at the speed of recognition."),
    ("CDX-005", 3900, 987,  "I.J.W.T.G.T.F.H.",     "Inverting surface and meaning on a single continuous edge."),
    ("CDX-006", 4700, 1597, "I.D.K.W.T.F.I.D.",     "Where the observer creates the code and resets the loop."),
]


def load_env():
    env = {}
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def load_font(size):
    for p in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def build_codex_png(sku, code, cap, line):
    os.makedirs(ART_DIR, exist_ok=True)
    w, h = 2400, 2800
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Sacred geometric 4D diamond crest in crisp vector lines
    cx, cy = w // 2, 1120
    draw.ellipse((cx - 640, cy - 640, cx + 640, cy + 640), outline=(56, 189, 248, 255), width=14)
    draw.ellipse((cx - 460, cy - 460, cx + 460, cy + 460), outline=(52, 211, 153, 255), width=10)
    outer = [(cx, cy - 600), (cx + 600, cy), (cx, cy + 600), (cx - 600, cy)]
    inner = [(cx, cy - 360), (cx + 360, cy), (cx, cy + 360), (cx - 360, cy)]
    draw.polygon(outer, outline=(56, 189, 248, 255), width=14)
    draw.polygon(inner, outline=(52, 211, 153, 255), width=12)
    for o_pt, i_pt in zip(outer, inner):
        draw.line([o_pt, i_pt], fill=(125, 211, 252, 255), width=10)

    f_top = load_font(74)
    f_sku = load_font(175)
    f_code = load_font(96)
    f_sub = load_font(56)

    def center_text(y, txt, font, color):
        bbox = draw.textbbox((0, 0), txt, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((w - tw) // 2, y), txt, font=font, fill=color)

    center_text(180, "ORACLE SYSTEMS // FIBONACCI COLLECTOR EDITION", f_top, (52, 211, 153, 255))
    center_text(1830, sku, f_sku, (240, 249, 255, 255))
    center_text(2060, code, f_code, (56, 189, 248, 255))
    center_text(2240, f"STRICT EDITION CAP: {cap} UNITS", f_sub, (226, 232, 240, 255))
    center_text(2350, line[:58], f_sub, (148, 163, 184, 255))

    fp = os.path.join(ART_DIR, f"{sku}.png")
    img.save(fp, format="PNG")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return fp, base64.b64encode(buf.getvalue()).decode("ascii")


def pick_blueprint_and_provider(hdrs):
    r_bp = requests.get(f"{BASE_URL}/catalog/blueprints.json", headers=hdrs, timeout=30)
    r_bp.raise_for_status()
    bps = r_bp.json()
    by_id = {b["id"]: b for b in bps if isinstance(b, dict) and "id" in b}
    chosen_bp = by_id.get(12) or by_id.get(6)
    if not chosen_bp:
        for b in bps:
            if "unisex" in str(b.get("title", "")).lower() and "tee" in str(b.get("title", "")).lower():
                chosen_bp = b
                break
    if not chosen_bp:
        chosen_bp = bps[0]
    bp_id = int(chosen_bp["id"])

    r_pp = requests.get(f"{BASE_URL}/catalog/blueprints/{bp_id}/print_providers.json", headers=hdrs, timeout=30)
    r_pp.raise_for_status()
    pps = r_pp.json()
    us_pps = [p for p in pps if (p.get("location") or {}).get("country") == "US"]
    chosen_pp = us_pps[0] if us_pps else pps[0]
    pp_id = int(chosen_pp["id"])

    r_var = requests.get(
        f"{BASE_URL}/catalog/blueprints/{bp_id}/print_providers/{pp_id}/variants.json",
        headers=hdrs,
        timeout=30,
    )
    r_var.raise_for_status()
    all_vars = r_var.json().get("variants") or []

    # Select Black S/M/L/XL/2XL if available, otherwise first 5 variants
    black_vars = [v for v in all_vars if "black" in str(v.get("title", "")).lower()]
    pool = black_vars if len(black_vars) >= 3 else all_vars
    preferred_sizes = ("S", "M", "L", "XL", "2XL")
    picked = []
    for sz in preferred_sizes:
        for v in pool:
            parts = [x.strip().upper() for x in str(v.get("title", "")).split("/")]
            if sz in parts and v not in picked:
                picked.append(v)
                break
    if not picked:
        picked = pool[:5]

    pos = "front"
    for ph in (picked[0].get("placeholders") or []):
        if ph.get("position") == "front":
            pos = "front"
            break
    else:
        if picked[0].get("placeholders"):
            pos = picked[0]["placeholders"][0].get("position", "front")

    print(f"[CATALOG] Blueprint={bp_id} ({chosen_bp.get('title','')[:42]}) | Provider={pp_id} ({chosen_pp.get('title','')}) | Variants={len(picked)} | Position={pos}")
    return bp_id, pp_id, picked, pos


def main():
    env = load_env()
    tok = env.get("PRINTIFY_API_TOKEN", "")
    shop_id = env.get("PRINTIFY_SHOP_ID", "")
    if not (tok and shop_id):
        print("[ABORT] Missing PRINTIFY_API_TOKEN or PRINTIFY_SHOP_ID in .env")
        sys.exit(1)

    hdrs = {
        "Authorization": "Bearer " + tok,
        "Content-Type": "application/json;charset=utf-8",
        "User-Agent": "OracleSystems/1.0",
    }

    # Check existing products so re-runs stay idempotent
    r_ex = requests.get(f"{BASE_URL}/shops/{shop_id}/products.json", headers=hdrs, timeout=20)
    r_ex.raise_for_status()
    raw_ex = r_ex.json()
    ex_list = raw_ex.get("data", []) if isinstance(raw_ex, dict) else (raw_ex if isinstance(raw_ex, list) else [])
    existing_skus = set()
    for p in ex_list:
        m = re.search(r"(CDX-00[1-6])", str(p.get("title", "")).upper())
        if m:
            existing_skus.add(m.group(1))

    bp_id, pp_id, picked_vars, pos = pick_blueprint_and_provider(hdrs)
    v_ids = [int(v["id"]) for v in picked_vars]

    created = 0
    for sku, price_cents, cap, code, line in CODEX_DROPS:
        if sku in existing_skus:
            print(f"  [SKIP] {sku} already exists in Printify shop {shop_id}")
            continue

        fp, b64 = build_codex_png(sku, code, cap, line)
        up = requests.post(
            f"{BASE_URL}/uploads/images.json",
            headers=hdrs,
            json={"file_name": f"{sku}_oracle_codex.png", "contents": b64},
            timeout=45,
        )
        if up.status_code not in (200, 201) or not up.json().get("id"):
            print(f"  [FAIL UPLOAD] {sku}: HTTP {up.status_code} {up.text[:160]}")
            continue
        img_id = up.json()["id"]

        payload = {
            "title": f"{sku} | Oracle Systems Codex Drop [{code}]",
            "description": f"{line} Strict Fibonacci collector edition capped at {cap} units. Fulfilled via Oracle Systems.",
            "blueprint_id": bp_id,
            "print_provider_id": pp_id,
            "variants": [{"id": vid, "price": price_cents, "is_enabled": True} for vid in v_ids],
            "print_areas": [
                {
                    "variant_ids": v_ids,
                    "placeholders": [
                        {
                            "position": pos,
                            "images": [{"id": img_id, "x": 0.5, "y": 0.5, "scale": 1, "angle": 0}],
                        }
                    ],
                }
            ],
        }

        pr = requests.post(f"{BASE_URL}/shops/{shop_id}/products.json", headers=hdrs, json=payload, timeout=45)
        if pr.status_code in (200, 201):
            pid = pr.json().get("id", "")
            print(f"  [CREATED] {sku} -> product_id={pid} | price=${price_cents/100:.2f} | variants={len(v_ids)}")
            created += 1
        else:
            print(f"  [FAIL PRODUCT] {sku}: HTTP {pr.status_code} {pr.text[:220]}")

    print(f"[DONE] Created={created} | ExistingSkipped={len(existing_skus)}")
    subprocess.run([sys.executable, os.path.join(ROOT, "modules", "sync_printify_sku_map.py")], cwd=ROOT)


if __name__ == "__main__":
    main()
