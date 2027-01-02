from __future__ import annotations

import base64
import datetime
import html
import json
from io import BytesIO
from pathlib import Path
from PIL import Image

ROOT         = Path(r"C:\Users\toome\Desktop\SovereignCore\Talent_Launch_2026")
CONFIG_PATH  = ROOT / "talent_config.json"
LIVE_DIR     = ROOT / "02_LIVE_CAMERA_HEADSHOTS"
LOOKBOOK_DIR = ROOT / "01_LOOKBOOK_REFERENCE"
OUT_DIR      = ROOT / "06_SUBMISSION_PACKETS" / "Agency_Portfolios"
MANIFEST_JS  = OUT_DIR / "agency_portfolios_manifest.json"
IMG_EXTS     = {".jpg", ".jpeg", ".png"}


def embed_jpg_b64(path: Path, max_dim: int = 720) -> str:
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        scale = min(1.0, max_dim / float(max(w, h)))
        if scale < 1.0:
            rgb = rgb.resize((max(64, int(w * scale)), max(64, int(h * scale))), Image.LANCZOS)
        buf = BytesIO()
        rgb.save(buf, format="JPEG", quality=84, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    a = cfg["actor"]

    live_imgs = sorted([p for p in LIVE_DIR.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS])
    look_imgs = sorted([p for p in LOOKBOOK_DIR.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS])

    live_cards = [(p.name, embed_jpg_b64(p, 680)) for p in live_imgs[:3]]
    look_cards = [(p.name, embed_jpg_b64(p, 560)) for p in look_imgs[:2]]

    agencies = [
        {
            "key": "CESD Talent Agency (New York)",
            "slug": "CESD_NY_Commercial_Print_Digital_Portfolio",
            "accent": "#2563eb",
            "tagline": "ON-CAMERA COMMERCIAL • PRINT-FASHION • DIGITAL CREATOR • VOICEOVER",
            "positioning": (
                "High-warmth, conflict-free Non-Union commercial leading man (35-45) with immediate camera trust, "
                "luminous naturally shifting green-hazel-grey eyes, and live teleprompter/hosting command. "
                "Built for national healthcare, fintech, automotive, lifestyle, and executive spokesperson campaigns."
            ),
            "archetypes": [
                "National Commercial Spokesperson & Relatable Family Lead (35-45)",
                "C-Suite / Fintech / AI Technology Executive & Founder",
                "Authentic First Responder / EMT / Healthcare Authority",
                "Upscale Lifestyle, Menswear & Luxury Print Model (6'0\" | 48R)"
            ],
            "credits": [
                ("Oracle Systems LLC — Brand Media & Video", "Lead On-Camera Host / Spokesperson", "New York / Digital Broadcast"),
                ("Clinical & Emergency Response Simulations", "Lead EMT / Medical Procedural Portrayal", "NYS Practical Assessment"),
                ("Executive & AI Technical Briefings", "Scripted Teleprompter & Improvised Host", "Digital / Multi-Platform")
            ],
            "edge_bullets": [
                "Zero national commercial category conflicts — immediately clear for buyout, broadcast, and digital spots.",
                "Real-world Emergency Medical Technician (EMT) training eliminates stiff clinical delivery in pharma/hospital spots.",
                "Self-contained broadcast home studio (4K camera, clean audio, Whisper-QC self-tape workflow) for 2-hour ECO-cast/self-tape turnarounds.",
                "New York Local Hire with full wardrobe sizing on file (6'0\" | 248 lbs | 48R | 36x34 | 13W)."
            ],
            "email_hook": (
                "I am submitting to CESD New York's On-Camera Commercial, Print-Fashion, and Digital divisions as a conflict-free "
                "Non-Union NYC local hire (playable 35-45). My casting lane blends high-warmth approachable spokesperson energy "
                "with real-world authority: I am NYS EMT trained (authentic medical/first-responder camera realism) and run on-camera "
                "scripted/teleprompter hosting for Oracle Systems LLC. With distinct naturally shifting green-hazel-grey eyes, a "
                "48R tailored frame, and a home broadcast setup for rapid same-day self-tapes, I am ready for immediate commercial, "
                "print, and digital bookings."
            )
        },
        {
            "key": "TAKE 3 TALENT",
            "slug": "TAKE3_NY_TV_Film_Commercial_Portfolio",
            "accent": "#059669",
            "tagline": "EPISODIC TV & FILM • CO-STAR / GUEST-STAR • COMMERCIAL • HOSTING",
            "positioning": (
                "Grounded, high-charisma New York dramatic and commercial actor (35-45) purpose-built for East Coast episodic "
                "procedurals, prestige streaming dramas, and national commercials. Combines authentic first-responder poise "
                "with effortless leading-man warmth."
            ),
            "archetypes": [
                "NYC Procedural Lead: Detective, Paramedic/EMT, ER Charge Nurse, Crisis Negotiator",
                "Prestige Drama Supporting / Guest-Star: Tech Founder, Attorney, Protective Father",
                "High-Warmth Commercial Principal & Brand Host",
                "Voiceover / Narration (Commanding, Warm, Grounded Baritone-Tenor)"
            ],
            "credits": [
                ("Oracle Systems LLC — Studio Productions", "Principal On-Camera Host & Voice Talent", "New York / Streaming"),
                ("NYS EMT High-Stakes Practical Simulations", "Lead Trauma & Cardiac Assessment Portrayal", "New York State"),
                ("Independent Digital & Technical Media", "Scripted Presenter & Improvised Dialogue", "New York")
            ],
            "edge_bullets": [
                "Authentic NYS EMT training delivers effortless procedural realism on NY medical, fire, and law-enforcement sets.",
                "High-contrast, naturally shifting green/hazel/grey eyes hold tight 85mm close-ups with zero over-acting.",
                "Fast self-tape & eco-cast turnaround with broadcast lighting, crisp audio, and verified pacing discipline.",
                "Tri-State NYC Local Hire with valid NYS Driver's License and flexible scheduling for callbacks and fittings."
            ],
            "email_hook": (
                "I am submitting to TAKE 3 TALENT's TV/Film, Commercial, and Print divisions as a New York local hire (Non-Union, "
                "playable 35-45). On camera, I bridge two high-booking East Coast lanes: grounded procedural authority (backed by "
                "completed NYS EMT training for authentic medical/first-responder roles) and high-warmth commercial/leading-man "
                "charisma (backed by scripted on-camera hosting for Oracle Systems LLC). I maintain a dedicated self-tape studio "
                "for fast same-day Eco-Casts and am ready to test or meet your team in Midtown."
            )
        },
        {
            "key": "Bloc NYC Talent Agency",
            "slug": "Bloc_NYC_Print_Lifestyle_Film_Portfolio",
            "accent": "#7c3aed",
            "tagline": "EDITORIAL PRINT • COMMERCIAL LIFESTYLE • FILM & TELEVISION",
            "positioning": (
                "Camera-ready, ageless 35-45 print and on-camera talent featuring naturally shifting green-hazel-grey eyes, "
                "clear youthful skin, symmetrical full smile, and a strong 6'0\" tailored 48R silhouette built for upscale "
                "menswear, active lifestyle, hospitality, and film/TV bookings."
            ),
            "archetypes": [
                "Upscale Menswear, Tailored Suiting & Luxury Hospitality Print",
                "Ageless Active Lifestyle, Fitness & Relatable Family Campaigns",
                "Charismatic Commercial Principal & Streaming Film/TV Supporting"
            ],
            "credits": [
                ("Oracle Systems LLC — Visual Media", "On-Camera Host & Brand Face", "New York"),
                ("Editorial Lookbook & Portrait Studies", "Menswear, Formal & Urban Lifestyle", "New York"),
                ("NYS EMT Procedural Simulations", "First Responder / Clinical Portrayal", "New York")
            ],
            "edge_bullets": [
                "Effortless shift between warm, disarming full-teeth commercial smile and sharp, composed editorial edge.",
                "Clean taper-fade grooming and exact wardrobe measurements (48R | 18/35-36 | 36x34 | 13W) streamline fittings.",
                "Non-Union, zero category conflicts, NYC Local Hire ready for studio shoots and location bookings."
            ],
            "email_hook": (
                "Submitting for Bloc NYC Print Models and Film & TV representation (Non-Union, NYC Local Hire, playable 35-45). "
                "My portfolio spans upscale menswear/lifestyle print and charismatic on-camera commercial/film work, anchored by "
                "naturally shifting green-hazel-grey eyes and a tailored 6'0\" 48R frame."
            )
        },
        {
            "key": "Henderson Hogan Agency",
            "slug": "Henderson_Hogan_NY_Theatrical_Portfolio",
            "accent": "#b45309",
            "tagline": "LEGIT THEATRICAL • FILM • PRESTIGE TELEVISION • STAGE",
            "positioning": (
                "Commanding, emotionally grounded New York theatrical actor (35-45) bringing lived operational poise, "
                "understated vocal authority, and authentic crisis-response instincts to film, prestige television, and stage."
            ),
            "archetypes": [
                "Dramatic Lead / Co-Star: Crisis Commander, Paramedic, Detective, Physician",
                "Complex Antagonist or Executive Strategist with Disarming Charm",
                "Grounded Blue-Collar / Working-Class Father & Protector"
            ],
            "credits": [
                ("NYS EMT Clinical & Emergency Simulations", "Lead High-Stakes Trauma Assessment", "New York"),
                ("Oracle Systems LLC — Scripted Media", "Principal On-Camera Presenter & Voice", "New York"),
                ("Self-Tape Dramatic Scene Work", "Crisis Lead / Procedural Monologue", "New York")
            ],
            "edge_bullets": [
                "Real-world emergency medical training translates into calm, credible stakes under close-up lenses.",
                "Disciplined vocal pacing, clean diction, and nuanced emotional range from warm humor to taut dramatic control.",
                "Non-Union NYC Local Hire ready for immediate self-tapes, chemistry reads, and East Coast shoots."
            ],
            "email_hook": (
                "Submitting for Henderson Hogan's New York Film, Television, and Theater roster (Non-Union, NYC Local Hire, "
                "playable 35-45). I bring grounded dramatic authority backed by real NYS EMT training and on-camera scripted "
                "experience, with immediate availability for self-tapes and in-person callbacks."
            )
        },
    ]

    manifest = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"), "portfolios": {}}

    for ag in agencies:
        out_html = OUT_DIR / f"{ag['slug']}.html"
        photos_html = "".join(
            f"<div class='ph'><img src='{b64}' alt='{html.escape(nm)}'><div class='cap'>{html.escape(nm)}</div></div>"
            for nm, b64 in live_cards
        )
        look_html = "".join(
            f"<div class='ph look'><img src='{b64}' alt='{html.escape(nm)}'><div class='cap'>Editorial Concept Ref: {html.escape(nm)}</div></div>"
            for nm, b64 in look_cards
        )
        arch_li = "".join(f"<li>{html.escape(x)}</li>" for x in ag["archetypes"])
        edge_li = "".join(f"<li>{html.escape(x)}</li>" for x in ag["edge_bullets"])
        cred_rows = "".join(
            f"<tr><td><strong>{html.escape(p)}</strong></td><td>{html.escape(r)}</td><td>{html.escape(l)}</td></tr>"
            for p, r, l in ag["credits"]
        )

        doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(a['full_name'])} — {html.escape(ag['key'])} Submission Portfolio &amp; Resume</title>
<style>
  @page {{ size: letter; margin: 0.45in; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #111827; background: #f8fafc; margin: 0; padding: 24px; }}
  .sheet {{ max-width: 900px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden; box-shadow: 0 8px 30px rgba(0,0,0,0.06); }}
  .hero {{ background: #0f172a; color: #f8fafc; padding: 28px 32px; border-bottom: 5px solid {ag['accent']}; display: flex; justify-content: space-between; align-items: flex-end; }}
  .hero h1 {{ margin: 0; font-size: 32px; letter-spacing: 0.6px; }}
  .hero .sub {{ color: #94a3b8; font-size: 12px; letter-spacing: 1.4px; margin-top: 6px; font-weight: 700; }}
  .hero .badge {{ background: {ag['accent']}; color: #fff; font-size: 11px; padding: 4px 10px; border-radius: 999px; display: inline-block; margin-bottom: 8px; font-weight: 700; letter-spacing: 0.8px; }}
  .hero .contact {{ text-align: right; font-size: 13px; line-height: 1.6; color: #e2e8f0; }}
  .body {{ padding: 26px 32px; }}
  .stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; background: #f1f5f9; padding: 14px 16px; border-radius: 8px; font-size: 12.5px; margin-bottom: 20px; border-left: 4px solid {ag['accent']}; }}
  h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 1.2px; color: {ag['accent']}; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 5px; margin: 22px 0 10px; }}
  p.pos {{ font-size: 14px; line-height: 1.55; margin: 0 0 12px; color: #1e293b; }}
  .gallery {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0 6px; }}
  .gallery2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 10px 0 6px; }}
  .ph {{ border: 1px solid #cbd5e1; border-radius: 8px; overflow: hidden; background: #0f172a; text-align: center; }}
  .ph img {{ width: 100%; height: 245px; object-fit: cover; object-position: top center; display: block; }}
  .ph.look img {{ height: 260px; }}
  .cap {{ font-size: 11px; color: #cbd5e1; padding: 6px 8px; word-break: break-all; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 6px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
  th {{ background: #f8fafc; font-size: 11.5px; text-transform: uppercase; color: #475569; }}
  ul {{ margin: 6px 0 0 18px; padding: 0; font-size: 13.5px; line-height: 1.55; }}
  li {{ margin-bottom: 5px; }}
  .foot {{ background: #f8fafc; border-top: 1px solid #e2e8f0; padding: 14px 32px; font-size: 11.5px; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>
<div class="sheet">
  <div class="hero">
    <div>
      <div class="badge">TAILORED SUBMISSION: {html.escape(ag['key'].upper())}</div>
      <h1>{html.escape(a['full_name'])}</h1>
      <div class="sub">{html.escape(ag['tagline'])}</div>
    </div>
    <div class="contact">
      <strong>{html.escape(a['union_status'])} &bull; {html.escape(a['work_market'])}</strong><br>
      {html.escape(a['email'])}<br>
      {html.escape(a['phone'])}<br>
      {html.escape(a['home_city'])}
    </div>
  </div>
  <div class="body">
    <div class="stats">
      <div><strong>Playable Age:</strong> {html.escape(a['age_range'])}</div>
      <div><strong>Height / Weight:</strong> {html.escape(a['height'])} / {html.escape(a['weight'])}</div>
      <div><strong>Eyes:</strong> {html.escape(a['eye_color'])}</div>
      <div><strong>Hair:</strong> {html.escape(a['hair'])}</div>
      <div><strong>Suit / Jacket:</strong> {html.escape(a['suit_size'])}</div>
      <div><strong>Shirt (Neck/Slv):</strong> {html.escape(a['shirt_neck_sleeve'])}</div>
      <div><strong>Waist x Inseam:</strong> {html.escape(a['waist_inseam'])}</div>
      <div><strong>Shoe Size:</strong> {html.escape(a['shoe_size'])}</div>
    </div>

    <h2>Verified Real-Camera Headshots (Unaltered Submission Set)</h2>
    <div class="gallery">{photos_html}</div>

    <h2>Casting Brand &amp; Strategic Positioning</h2>
    <p class="pos">{html.escape(ag['positioning'])}</p>

    <h2>Primary Casting Archetypes</h2>
    <ul>{arch_li}</ul>

    <h2>On-Camera, Hosting &amp; Procedural Experience</h2>
    <table>
      <tr><th>Project / Production</th><th>Role / Capacity</th><th>Market / Format</th></tr>
      {cred_rows}
    </table>

    <h2>Competitive Edge &amp; Special Skills</h2>
    <ul>{edge_li}</ul>

    {"<h2>Wardrobe &amp; Editorial Concept Reference (AI Visual Style Target Only — Not Headshots)</h2><div class='gallery2'>" + look_html + "</div>" if look_html else ""}
  </div>
  <div class="foot">
    <span>Conflict-Free Non-Union &bull; Immediate Self-Tape &amp; NYC Callback Availability</span>
    <span>Prepared for {html.escape(ag['key'])} &bull; {datetime.date.today().isoformat()}</span>
  </div>
</div>
</body>
</html>"""
        out_html.write_text(doc, encoding="utf-8")
        manifest["portfolios"][ag["key"]] = {
            "html_path": str(out_html),
            "email_hook": ag["email_hook"],
            "tagline": ag["tagline"],
        }
        print(f"  [BUILT] {out_html.name}")

    # Build Master Portfolio Index page for 1-click viewing / Print-to-PDF
    links_html = "".join(
        f"<div style='margin:10px 0;padding:14px;background:#161b22;border:1px solid #30363d;border-radius:8px;'>"
        f"<div style='font-size:16px;font-weight:700;color:#58a6ff;'>{html.escape(k)}</div>"
        f"<div style='font-size:12px;color:#8b949e;margin:4px 0 10px;'>{html.escape(v['tagline'])}</div>"
        f"<a href='{Path(v['html_path']).name}' target='_blank' style='display:inline-block;padding:8px 14px;background:#238636;color:#fff;text-decoration:none;border-radius:6px;font-weight:600;'>Open Tailored Portfolio &amp; Resume (Ctrl+P -> Save as PDF)</a></div>"
        for k, v in manifest["portfolios"].items()
    )
    index_html = OUT_DIR / "INDEX_All_Agency_Portfolios.html"
    index_html.write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>Thomas Toomer II — Agency-Tailored Portfolios</title></head>"
        "<body style='background:#0d1117;color:#e6edf3;font-family:Segoe UI,sans-serif;max-width:860px;margin:32px auto;padding:0 20px;'>"
        "<h1>Thomas Toomer II — Custom Agency Submission Portfolios</h1>"
        "<p style='color:#8b949e;'>Each portfolio below is uniquely engineered with agency-specific casting jargon, verified real-camera headshots, exact wardrobe measurements, and tailored positioning. CESD and TAKE 3 receive their custom pitch &amp; portfolio packet automatically on Monday at 9:15 AM EST.</p>"
        + links_html + "</body></html>",
        encoding="utf-8",
    )
    manifest["index_html"] = str(index_html)
    MANIFEST_JS.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[INDEX] Master Portfolio Hub -> {index_html}")


if __name__ == "__main__":
    main()