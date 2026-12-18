import csv
import json
import os
from datetime import datetime, timedelta

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
LAUNCH_DATE = datetime.now()

# 6-Part Drop Matrix: Fibonacci cadence + Fibonacci edition caps + Mobius 4D loop
COLLECTION = [
    {
        "sku": "CDX-001",
        "title": "CODE 001 // THE HAPPY LIFE PROTOCOL",
        "state_0_prompt": "THE SECRET TO A HAPPY LIFE:",
        "code_string": "S.T.F.U.A.M.Y.O.F.B.",
        "state_1_collapse": "Shut The Fuck Up And Mind Your Own Fucking Business.",
        "fib_day_offset": 1,
        "fib_edition_cap": 144,
        "price_usd": 28.00,
        "dimension_layer": "1D // POINT ANCHOR",
        "mobius_axiom": "Before observation, every symbol holds infinite states..."
    },
    {
        "sku": "CDX-002",
        "title": "CODE 002 // THE DAILY MANTRA",
        "state_0_prompt": "MY DAILY MANTRA:",
        "code_string": "W.I.T.A.F.I.W.W.P.",
        "state_1_collapse": "What In The Actual Fuck Is Wrong With People.",
        "fib_day_offset": 2,
        "fib_edition_cap": 233,
        "price_usd": 29.00,
        "dimension_layer": "2D // FLAT PLANE",
        "mobius_axiom": "...until a boundary folds flat ink across space..."
    },
    {
        "sku": "CDX-003",
        "title": "CODE 003 // THE GOLDEN RULE",
        "state_0_prompt": "THE GOLDEN RULE:",
        "code_string": "D.F.W.M.A.I.W.F.W.Y.",
        "state_1_collapse": "Don't Fuck With Me And I Won't Fuck With You.",
        "fib_day_offset": 3,
        "fib_edition_cap": 377,
        "price_usd": 31.00,
        "dimension_layer": "3D // VOLUME FORM",
        "mobius_axiom": "...turning silent geometry into a living signal..."
    },
    {
        "sku": "CDX-004",
        "title": "CODE 004 // THE BOARDROOM SIGNAL",
        "state_0_prompt": "WHAT EVERYONE IN THIS ROOM IS THINKING:",
        "code_string": "T.M.C.H.B.A.F.E.",
        "state_1_collapse": "This Meeting Could Have Been A Fucking Email.",
        "fib_day_offset": 5,
        "fib_edition_cap": 610,
        "price_usd": 34.00,
        "dimension_layer": "4D // SPACETIME RECOGNITION",
        "mobius_axiom": "...that travels through time at the speed of recognition..."
    },
    {
        "sku": "CDX-005",
        "title": "CODE 005 // THE EXIT VECTOR",
        "state_0_prompt": "FIVE MINUTES AFTER ARRIVING ANYWHERE:",
        "code_string": "I.J.W.T.G.T.F.H.",
        "state_1_collapse": "I Just Want To Go The Fuck Home.",
        "fib_day_offset": 8,
        "fib_edition_cap": 987,
        "price_usd": 39.00,
        "dimension_layer": "MOBIUS TWIST // SINGLE-SIDED EDGE",
        "mobius_axiom": "...inverting surface and meaning on a single continuous edge..."
    },
    {
        "sku": "CDX-006",
        "title": "CODE 006 // HUMAN CAPTCHA (FLAGSHIP HOODIE)",
        "state_0_prompt": "HUMAN CAPTCHA - PROVE YOU'RE NOT A BOT:",
        "code_string": "I.D.K.W.T.F.I.D.",
        "state_1_collapse": "I Don't Know What The Fuck I'm Doing.",
        "fib_day_offset": 13,
        "fib_edition_cap": 1597,
        "price_usd": 47.00,
        "dimension_layer": "UNIFIED LOOP // THEORY OF EVERYTHING",
        "mobius_axiom": "...where the observer creates the code, and the code resets the observer -> [LOOP TO CDX-001]"
    }
]

def build_artifacts():
    manifest = {
        "brand_engine": "CODEX // MOBIUS PROTOCOL",
        "generated_utc": LAUNCH_DATE.strftime("%Y-%m-%d %H:%M:%S"),
        "architecture": {
            "cadence": "Fibonacci Day Sequence [1, 2, 3, 5, 8, 13]",
            "scarcity": "Fibonacci Edition Caps [144, 233, 377, 610, 987, 1597]",
            "topology": "3D Garment -> 4D Time/Attention Fold -> Mobius Continuous Axiom"
        },
        "drops": []
    }

    csv_path = os.path.join(OUT_DIR, "shopify_printify_catalog.csv")
    json_path = os.path.join(OUT_DIR, "mobius_manifest.json")
    scripts_path = os.path.join(OUT_DIR, "viral_scripts_queue.txt")

    with open(csv_path, "w", newline="", encoding="utf-8") as cf:
        writer = csv.writer(cf)
        writer.writerow([
            "Handle", "Title", "Body (HTML)", "Vendor", "Type",
            "Tags", "Variant SKU", "Variant Price", "Variant Inventory Qty"
        ])

        script_lines = []
        for item in COLLECTION:
            drop_date = (LAUNCH_DATE + timedelta(days=item["fib_day_offset"])).strftime("%Y-%m-%d")
            item_out = dict(item)
            item_out["drop_date"] = drop_date
            manifest["drops"].append(item_out)

            # Ad-safe HTML description (ZERO explicit words in storefront copy)
            body_html = (
                f"<p><strong>{item['state_0_prompt']}</strong><br>"
                f"<code>{item['code_string']}</code></p>"
                f"<p><em>Layer:</em> {item['dimension_layer']}<br>"
                f"<em>Limited Numbered Run:</em> {item['fib_edition_cap']} Units (Fibonacci Series)<br>"
                f"<em>Hidden Hem-Tag Cipher:</em> &ldquo;{item['mobius_axiom']}&rdquo;</p>"
                f"<p>If you decoded it in under 3 seconds, you don't need the translation.</p>"
            )

            writer.writerow([
                item["sku"].lower(),
                item["title"],
                body_html,
                "Oracle Systems LLC",
                "Heavyweight Apparel",
                f"codex,fibonacci,{item['sku']},mobius-drop",
                item["sku"],
                f"{item['price_usd']:.2f}",
                item["fib_edition_cap"]
            ])

            script_lines.append(
                f"=== {item['sku']} | DROP DATE: {drop_date} | CAP: {item['fib_edition_cap']} ===\n"
                f"VISUAL (7s static hold): Hold up matte-black garment showing:\n"
                f"   {item['state_0_prompt']}\n"
                f"   {item['code_string']}\n"
                f"ON-SCREEN TEXT (0:00-0:07): \"If your brain read this in under 3 seconds, drop a skull.\"\n"
                f"CAPTION: Limited {item['fib_edition_cap']}-unit numbered run. Hidden hem cipher {item['sku']}/006. Link in bio.\n"
                f"PINNED COMMENT RULE: DO NOT TRANSLATE. Let the comment section fight over it.\n"
            )

    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(manifest, jf, indent=2)

    with open(scripts_path, "w", encoding="utf-8") as sf:
        sf.write("\n".join(script_lines))

    return manifest, csv_path, json_path, scripts_path

def render_hud(manifest, csv_path, json_path, scripts_path):
    os.system("cls" if os.name == "nt" else "clear")
    print("=" * 86)
    print("  CODEX LAUNCH ENGINE // FIBONACCI-MOBIUS SUPERPOSITION HUD")
    print("=" * 86)
    print(f"  {'SKU':<9} {'DROP DATE':<12} {'CAP':<6} {'PRICE':<8} {'CODE STRING':<24} {'DIMENSION LAYER'}")
    print("-" * 86)
    for d in manifest["drops"]:
        print(
            f"  {d['sku']:<9} {d['drop_date']:<12} {d['fib_edition_cap']:<6} "
            f"${d['price_usd']:<7.2f} {d['code_string']:<24} {d['dimension_layer']}"
        )
    print("-" * 86)
    print("  HIDDEN MOBIUS LOOP (READ CDX-001 -> CDX-006 -> CDX-001):")
    for d in manifest["drops"]:
        print(f"   [{d['sku']}] {d['mobius_axiom']}")
    print("=" * 86)
    print("  GENERATED DEPLOYMENT ARTIFACTS:")
    print(f"   [1] Store Import CSV : {csv_path}")
    print(f"   [2] Web Gateway JSON : {json_path}")
    print(f"   [3] Viral Reel Queue : {scripts_path}")
    print("=" * 86)

if __name__ == "__main__":
    m, c, j, s = build_artifacts()
    render_hud(m, c, j, s)
