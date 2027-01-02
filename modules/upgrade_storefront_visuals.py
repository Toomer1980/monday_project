import glob
import json
import os
import py_compile
import shutil
import subprocess
import sys

try:
    from PIL import Image, ImageOps
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
    from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_PREV = os.path.join(ROOT, "static", "previews")
THUMB_SRC = os.path.join(ROOT, "Content_Vault_52Weeks", "thumbnails")
CODEX_SRC = os.path.join(ROOT, "deliverables", "printify_art")
HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
BACKUP_FP = r"C:\SovereignCore_Quarantine_Copies\revenue_streams_hub.pre_visual_upgrade.py"


def build_web_previews():
    os.makedirs(STATIC_PREV, exist_ok=True)
    built = 0

    # A. Convert real 4K Vault thumbnails into crisp 960x540 web previews
    for idx, fp in enumerate(sorted(glob.glob(os.path.join(THUMB_SRC, "Week_*_THUMB.png")))[:9], start=6):
        out_fp = os.path.join(STATIC_PREV, f"vault_ep{idx:02d}.jpg")
        img = Image.open(fp).convert("RGB")
        img = ImageOps.fit(img, (960, 540), method=Image.Resampling.LANCZOS)
        img.save(out_fp, format="JPEG", quality=88, optimize=True)
        built += 1

    # B. Convert Codex Printify art into crisp obsidian-backed 800x800 collector cards
    for fp in sorted(glob.glob(os.path.join(CODEX_SRC, "CDX-*.png"))):
        sku = os.path.splitext(os.path.basename(fp))[0].upper()
        out_fp = os.path.join(STATIC_PREV, f"{sku}.jpg")
        bg = Image.new("RGB", (800, 800), (10, 14, 24))
        fg = Image.open(fp).convert("RGBA")
        fg.thumbnail((740, 740), Image.Resampling.LANCZOS)
        bg.paste(fg, ((800 - fg.width) // 2, (800 - fg.height) // 2), fg)
        bg.save(out_fp, format="JPEG", quality=90, optimize=True)
        built += 1

    print(f"  [PREVIEWS] Generated {built} high-res web preview image(s) -> static/previews/")
    return built


def inject_visual_upgrade():
    if not os.path.exists(HUB_FP):
        print(f"  [WARN] Missing {HUB_FP}")
        return False

    orig = open(HUB_FP, encoding="utf-8-sig").read()
    os.makedirs(os.path.dirname(BACKUP_FP), exist_ok=True)
    shutil.copy2(HUB_FP, BACKUP_FP)

    marker = "/* SOVEREIGN_VISUAL_UPGRADE_V2 */"
    if marker in orig:
        print("  [OK] Storefront already carries SOVEREIGN_VISUAL_UPGRADE_V2 styling.")
        return True

    # 1. Ensure /static/previews/<filename> route exists in revenue_streams_hub.py
    src = orig
    route_snippet = (
        "\n# SOVEREIGN_PREVIEW_ROUTE_V2\n"
        "@app.route('/static/previews/<path:filename>')\n"
        "def _serve_sovereign_previews(filename):\n"
        "    from flask import send_from_directory\n"
        "    return send_from_directory(os.path.join(ROOT, 'static', 'previews'), filename)\n"
    )
    if "SOVEREIGN_PREVIEW_ROUTE_V2" not in src and "@app.route(" in src:
        pos = src.find("@app.route(")
        src = src[:pos] + route_snippet + "\n" + src[pos:]

    # 2. Inject Studio Obsidian-Gold-Cyan CSS + 4K Preview Gallery Injector right before </head> or </body>
    upgrade_block = (
        "<style>\n"
        "/* SOVEREIGN_VISUAL_UPGRADE_V2 */\n"
        "body { background: radial-gradient(circle at 20% 0%, #0f1b2e 0%, #060913 60%, #03050a 100%) !important; color: #f1f5f9 !important; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif !important; }\n"
        ".sv-hero-strip { max-width: 1240px; margin: 18px auto 24px auto; padding: 20px; border-radius: 16px; background: linear-gradient(135deg, rgba(15,23,42,0.92), rgba(8,47,73,0.65)); border: 1px solid rgba(56,189,248,0.35); box-shadow: 0 20px 50px rgba(0,0,0,0.55); }\n"
        ".sv-hero-title { font-size: 13px; letter-spacing: 0.16em; text-transform: uppercase; color: #38bdf8; font-weight: 700; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }\n"
        ".sv-preview-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }\n"
        ".sv-prev-card { position: relative; border-radius: 12px; overflow: hidden; border: 1px solid rgba(148,163,184,0.22); background: #0b1120; transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease; }\n"
        ".sv-prev-card:hover { transform: translateY(-4px); border-color: #38bdf8; box-shadow: 0 12px 30px rgba(56,189,248,0.25); }\n"
        ".sv-prev-card img { width: 100%; height: 150px; object-fit: cover; display: block; }\n"
        ".sv-prev-cap { padding: 10px 12px; font-size: 12px; font-weight: 600; color: #e2e8f0; display: flex; justify-content: space-between; }\n"
        ".sv-badge { background: rgba(52,211,153,0.16); color: #34d399; border: 1px solid rgba(52,211,153,0.4); padding: 2px 7px; border-radius: 999px; font-size: 10px; }\n"
        ".card, .sku-card, .product-card { background: rgba(15,23,42,0.78) !important; border: 1px solid rgba(56,189,248,0.22) !important; border-radius: 14px !important; backdrop-filter: blur(10px); transition: transform .2s ease, border-color .2s ease !important; }\n"
        ".card:hover, .sku-card:hover, .product-card:hover { transform: translateY(-3px); border-color: rgba(52,211,153,0.65) !important; box-shadow: 0 14px 34px rgba(0,0,0,0.45) !important; }\n"
        "</style>\n"
        "<script>\n"
        "window.addEventListener('DOMContentLoaded', function() {\n"
        "  if (document.getElementById('sv4kHero')) return;\n"
        "  var sec = document.createElement('section');\n"
        "  sec.id = 'sv4kHero';\n"
        "  sec.className = 'sv-hero-strip';\n"
        "  sec.innerHTML = '<div class=\"sv-hero-title\"><span>ORACLE SYSTEMS // 4K UHD &amp; FIBONACCI COLLECTOR PREVIEWS</span><span class=\"sv-badge\">LIVE STRIPE + PRINTIFY</span></div>' +\n"
        "    '<div class=\"sv-preview-grid\">' +\n"
        "    '<div class=\"sv-prev-card\"><img src=\"/static/previews/vault_ep06.jpg\" alt=\"4K Master Ep06\"/><div class=\"sv-prev-cap\"><span>4K UHD 4D Alignment</span><span class=\"sv-badge\">3840x2160</span></div></div>' +\n"
        "    '<div class=\"sv-prev-card\"><img src=\"/static/previews/vault_ep07.jpg\" alt=\"4K Master Ep07\"/><div class=\"sv-prev-cap\"><span>Studio VFX Pack</span><span class=\"sv-badge\">$499</span></div></div>' +\n"
        "    '<div class=\"sv-prev-card\"><img src=\"/static/previews/CDX-001.jpg\" alt=\"CDX-001 Drop\"/><div class=\"sv-prev-cap\"><span>CDX-001 Collector Tee</span><span class=\"sv-badge\">Cap 144</span></div></div>' +\n"
        "    '<div class=\"sv-prev-card\"><img src=\"/static/previews/CDX-006.jpg\" alt=\"CDX-006 Drop\"/><div class=\"sv-prev-cap\"><span>CDX-006 Apex Edition</span><span class=\"sv-badge\">Cap 1597</span></div></div>' +\n"
        "    '</div>';\n"
        "  var anchor = document.querySelector('main, .container, .catalog-grid, #catalog') || document.body.firstChild;\n"
        "  if (anchor && anchor.parentNode) { anchor.parentNode.insertBefore(sec, anchor); }\n"
        "  document.querySelectorAll('img').forEach(function(im){\n"
        "    var m = (im.src || '').match(/(CDX-00[1-6])/i);\n"
        "    if (m) { im.src = '/static/previews/' + m[1].toUpperCase() + '.jpg'; }\n"
        "  });\n"
        "});\n"
        "</script>\n"
    )

    if "</head>" in src:
        src = src.replace("</head>", upgrade_block + "</head>", 1)
    elif "</body>" in src:
        src = src.replace("</body>", upgrade_block + "</body>", 1)
    else:
        print("  [WARN] No </head> or </body> tag found inside modules/revenue_streams_hub.py; skipping HTML inject.")
        return False

    with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)

    try:
        py_compile.compile(HUB_FP, doraise=True)
        print("  [PASS] Upgraded /catalog UI + real 4K/Codex previews in modules/revenue_streams_hub.py")
        return True
    except Exception as ex:
        with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(orig)
        print(f"  [ROLLBACK] Syntax error prevented: {ex}")
        return False


def main():
    print("=" * 74)
    print(" SOVEREIGNCORE // STOREFRONT VISUALS & 4K PREVIEW UPGRADE")
    print("=" * 74)
    build_web_previews()
    inject_visual_upgrade()
    print("=" * 74)


if __name__ == "__main__":
    main()
