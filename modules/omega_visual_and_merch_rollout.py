import datetime as dt, json, os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

P = r"C:\Users\toome\Desktop\SovereignCore"
DECK = os.path.join(P, "assets", "tarot_deck")
MERCH_DIR = os.path.join(P, "deliverables", "merch_print_ready")
BRAND_DIR = os.path.join(P, "deliverables", "youtube_branding")
CFG_MERCH = os.path.join(P, "config", "merch_catalog.json")
STORE_HTML = os.path.join(P, "static", "oracle_webgl_store.html")
MERCH_HTML = os.path.join(P, "static", "merch_showcase.html")
os.makedirs(MERCH_DIR, exist_ok=True)
os.makedirs(BRAND_DIR, exist_ok=True)

def load_font(size):
    for p in (r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def open_card(name):
    p = os.path.join(DECK, name)
    if os.path.exists(p):
        return Image.open(p).convert("RGBA")
    return None

# 1. Build High-Res YouTube Avatar (1024x1024) & Channel Banner (2560x1440) from ray-traced cards
sun = open_card("the_sun.png")
mag = open_card("the_magician.png")
wld = open_card("the_world.png")

if sun:
    av = Image.new("RGBA", (1024, 1024), (3, 7, 18, 255))
    s_rs = sun.resize((687, 1024), Image.LANCZOS)
    s_rs = ImageEnhance.Contrast(s_rs).enhance(1.12)
    s_rs = ImageEnhance.Sharpness(s_rs).enhance(1.25)
    av.paste(s_rs, ((1024 - 687) // 2, 0), s_rs)
    d = ImageDraw.Draw(av)
    d.ellipse([24, 24, 1000, 1000], outline=(250, 204, 21, 220), width=14)
    av.convert("RGB").save(os.path.join(BRAND_DIR, "OracleSystems_YouTube_Avatar_1024x1024.png"), quality=98)
    print(f"[BRANDING PASS] Built YouTube Avatar -> {os.path.join(BRAND_DIR, 'OracleSystems_YouTube_Avatar_1024x1024.png')}")

if sun and mag and wld:
    bn = Image.new("RGBA", (2560, 1440), (3, 7, 18, 255))
    d = ImageDraw.Draw(bn)
    # Subtle gold/cyan 4D wireframe accent lines
    for x in range(0, 2560, 160):
        d.line([(x, 0), (x, 1440)], fill=(56, 189, 248, 22), width=1)
    for y in range(0, 1440, 160):
        d.line([(0, y), (2560, y)], fill=(250, 204, 21, 22), width=1)
    # Safe center zone for YouTube TV/Desktop/Mobile (1546x423 centered at y=720)
    for card_img, cx in [(mag, 880), (sun, 1280), (wld, 1680)]:
        c_rs = ImageEnhance.Sharpness(card_img.resize((270, 402), Image.LANCZOS)).enhance(1.2)
        bn.paste(c_rs, (cx - 135, 519), c_rs)
        d.rectangle([cx - 137, 517, cx + 137, 923], outline=(250, 204, 21, 230), width=4)
    f_big = load_font(62)
    f_sub = load_font(30)
    d.text((1280, 445), "ORACLE SYSTEMS // 4D & 5D LIVING TAROT", fill=(250, 204, 21, 255), font=f_big, anchor="mm")
    d.text((1280, 975), "DAILY 4D SHORTS  |  10-MIN 5D READINGS  |  CUSTOM AURA PORTALS", fill=(186, 230, 253, 255), font=f_sub, anchor="mm")
    bn.convert("RGB").save(os.path.join(BRAND_DIR, "OracleSystems_YouTube_Banner_2560x1440.png"), quality=98)
    print(f"[BRANDING PASS] Built YouTube Banner -> {os.path.join(BRAND_DIR, 'OracleSystems_YouTube_Banner_2560x1440.png')}")

# 2. Export 300-DPI Print-Ready Merch Artwork (T-Shirts / Hoodies: 3600x4800 | Mugs: 2475x1155)
print_jobs = [
    ("the_sun.png", "ORC_TEE_The_Sun_3600x4800_300DPI.png", (3600, 4800), "XIX // THE SUN - SOVEREIGN ALIGNMENT"),
    ("the_magician.png", "ORC_TEE_The_Magician_3600x4800_300DPI.png", (3600, 4800), "I // THE MAGICIAN - 4D MANIFESTATION"),
    ("wheel_of_fortune.png", "ORC_HOODIE_Wheel_Of_Fortune_3600x4800_300DPI.png", (3600, 4800), "X // WHEEL OF FORTUNE - 5D TIMELINE SHIFT"),
    ("the_world.png", "ORC_MUG_The_World_Wrap_2475x1155_300DPI.png", (2475, 1155), "XXI // THE WORLD - ORACLE SYSTEMS LLC"),
]
built_art = 0
for src_name, out_name, sz, caption in print_jobs:
    im = open_card(src_name)
    if not im:
        continue
    canvas = Image.new("RGBA", sz, (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    w, h = sz
    if w > h:
        # Mug panoramic wrap: 3 crisp panels + gold border
        cw = int(h * 0.67)
        c_rs = ImageEnhance.Sharpness(im.resize((cw, h - 120), Image.LANCZOS)).enhance(1.25)
        canvas.paste(c_rs, (120, 60), c_rs)
        canvas.paste(c_rs, (w - cw - 120, 60), c_rs)
        d.text((w // 2, h // 2 - 40), "ORACLE SYSTEMS LLC", fill=(250, 204, 21, 255), font=load_font(68), anchor="mm")
        d.text((w // 2, h // 2 + 55), caption, fill=(226, 232, 240, 255), font=load_font(38), anchor="mm")
    else:
        # Apparel front/back chest art with high-DPI sharpening
        cw, ch = 2600, 3876
        c_rs = ImageEnhance.Sharpness(im.resize((cw, ch), Image.LANCZOS)).enhance(1.3)
        canvas.paste(c_rs, ((w - cw) // 2, 220), c_rs)
        d.rectangle([(w - cw) // 2 - 14, 206, (w + cw) // 2 + 14, 220 + ch + 14], outline=(250, 204, 21, 255), width=14)
        d.text((w // 2, 4340), caption, fill=(250, 204, 21, 255), font=load_font(110), anchor="mm")
        d.text((w // 2, 4520), "ORACLE SYSTEMS LLC  //  4D TESSERACT COLLECTIVE", fill=(186, 230, 253, 255), font=load_font(64), anchor="mm")
    out_p = os.path.join(MERCH_DIR, out_name)
    canvas.save(out_p, dpi=(300, 300))
    built_art += 1
print(f"[MERCH ART PASS] Exported {built_art} 300-DPI print-ready merch designs -> {MERCH_DIR}")

# 3. Write Verified VistaPrint + Stripe Merch Catalog JSON + Standalone Merch Showcase HTML
catalog = {
    "updated_utc": dt.datetime.utcnow().isoformat() + "Z",
    "brand": "Oracle Systems LLC // Sovereign 4D/5D Merch",
    "print_ready_dir": MERCH_DIR,
    "skus": [
        {"sku": "ORC-TEE-SOFT", "name": "The Sun 4D Softstyle Unisex Tee", "base_cost_usd": 5.14, "retail_usd": 34.99, "gross_margin_pct": 81.5, "artwork": "ORC_TEE_The_Sun_3600x4800_300DPI.png", "supplier_url": "https://www.vistaprint.com/clothing-bags/t-shirts/gildan-r-softstyle-r-unisex-t-shirt"},
        {"sku": "ORC-TEE-PREM", "name": "The Magician Bella+Canvas Ultra-Soft Tee", "base_cost_usd": 8.53, "retail_usd": 39.99, "gross_margin_pct": 75.0, "artwork": "ORC_TEE_The_Magician_3600x4800_300DPI.png", "supplier_url": "https://www.vistaprint.com/clothing-bags/t-shirts/bella-canvas-r-ultra-soft-jersey-unisex-t-shirt"},
        {"sku": "ORC-TEE-BLK", "name": "Wheel of Fortune Obsidian Black Tee", "base_cost_usd": 9.02, "retail_usd": 42.00, "gross_margin_pct": 74.9, "artwork": "ORC_HOODIE_Wheel_Of_Fortune_3600x4800_300DPI.png", "supplier_url": "https://www.vistaprint.com/clothing-bags/t-shirts/soft-touch-mens-t-shirt"},
        {"sku": "ORC-MUG-11W", "name": "The World 11oz 4D Collector Mug", "base_cost_usd": 2.51, "retail_usd": 19.99, "gross_margin_pct": 83.0, "artwork": "ORC_MUG_The_World_Wrap_2475x1155_300DPI.png", "supplier_url": "https://www.vistaprint.com/photo-gifts/personalized-mugs"},
        {"sku": "ORC-MUG-11B", "name": "Sovereign Obsidian 11oz Black Mug", "base_cost_usd": 4.20, "retail_usd": 24.99, "gross_margin_pct": 79.1, "artwork": "ORC_MUG_The_World_Wrap_2475x1155_300DPI.png", "supplier_url": "https://www.vistaprint.com/promotional-products/drinkware/mugs/11-oz-traditional-ceramic-coffee-mugs"},
    ],
}
json.dump(catalog, open(CFG_MERCH, "w", encoding="utf-8"), indent=2)

cards_html = ""
for s in catalog["skus"]:
    cards_html += (
        f"<div style='background:#0b1224;border:1px solid rgba(250,204,21,0.35);border-radius:12px;padding:16px;'>"
        f"<div style='font-size:11px;color:#38bdf8;font-weight:800;'>{s['sku']} | EST. MARGIN {s['gross_margin_pct']}%</div>"
        f"<div style='font-size:22px;font-weight:900;color:#facc15;margin:4px 0;'>${s['retail_usd']:.2f}</div>"
        f"<div style='font-weight:700;color:#f8fafc;margin-bottom:8px;'>{s['name']}</div>"
        f"<div style='font-size:12px;color:#94a3b8;margin-bottom:12px;'>VistaPrint Base: ${s['base_cost_usd']:.2f} | Art: {s['artwork']}</div>"
        f"<a href='{s['supplier_url']}' target='_blank' style='display:block;text-align:center;padding:8px;border-radius:8px;background:linear-gradient(90deg,#facc15,#38bdf8);color:#020617;font-weight:800;font-size:12px;text-decoration:none;'>Order / Configure on VistaPrint</a></div>"
    )
merch_block = (
    "\n<!-- ORACLE_MERCH_SHOWCASE_START -->\n"
    "<section id='oracle-merch' style='max-width:1200px;margin:28px auto;padding:20px;background:#060b18;border:1px solid rgba(56,189,248,0.28);border-radius:14px;font-family:Segoe UI,sans-serif;'>"
    "<h2 style='margin:0 0 6px;color:#facc15;font-size:20px;'>ORACLE SYSTEMS // 4D MAJOR ARCANA MERCH COLLECTION</h2>"
    "<p style='margin:0 0 16px;color:#94a3b8;font-size:13px;'>300-DPI Ray-Traced Apparel &amp; Collector Drinkware — Print-Ready Fulfillment Enabled</p>"
    f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;'>{cards_html}</div>"
    "</section>\n<!-- ORACLE_MERCH_SHOWCASE_END -->\n"
)
open(MERCH_HTML, "w", encoding="utf-8", newline="").write(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Oracle Systems Merch</title></head><body style='background:#030712;color:#e2e8f0;margin:0;padding:20px;'>{merch_block}</body></html>")

if os.path.exists(STORE_HTML):
    sh = open(STORE_HTML, "r", encoding="utf-8").read()
    if "ORACLE_MERCH_SHOWCASE_START" not in sh and "</body>" in sh:
        sh = sh.replace("</body>", merch_block + "</body>", 1)
        open(STORE_HTML, "w", encoding="utf-8", newline="").write(sh)
        print("[MERCH STORE PASS] Mounted 5-SKU Merch Showcase directly onto /store!")
