import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_MD = os.path.join(ROOT, "deliverables", "RESUME_VERIFIED_ENGINEERING_ADDITIONS.md")
RES_DOCX = os.path.join(ROOT, "deliverables", "Thomas_Toomer_Verified_Engineering_Addendum_2026.docx")

clean_md = """# VERIFIED ENGINEERING & AI SYSTEMS RESUME ADDITIONS (THOMAS TOOMER)

## Founder & Principal Systems Architect - Oracle Systems LLC (Oxford, NY | 2025 - Present)
* **Cloud E-Commerce & Payment Infrastructure:** Architected and deployed a 118-SKU Python/Flask/Gunicorn cloud storefront (`Apex V5.1`) on Render integrated with Stripe Checkout, Shopify (`APEX10` promotions), and Printify fulfillment APIs with zero-downtime health checks (`/api/health`) and automated backup replication.
* **Real-Time 4D GPU Graphics & Broadcast Media Pipeline:** Engineered a standalone OpenGL/GLSL (`ModernGL`) 4D stereographic raymarching engine on a 4 GB RTX 2050 that renders native 4K (3840x2160) audio-reactive video synchronized to `-14 LUFS` mastered neural voiceover (`edge-tts` + FFmpeg sidechain ducking), paired with a `512 KB` chunked resumable YouTube Data API uploader resilient to 2.2 Mb/s DSL links.
* **Edge-AI Autonomous Operations (`SovereignCore` / `M.O.N.D.A.Y.`):** Built a closed-loop Observe-Diagnose-Heal telemetry orchestrator powered by local Ollama models (`qwen3.5:2b-q4_K_M`, `qwen2.5-coder:3b`, `llama3.2:3b`) tuned with Flash Attention and `q8_0` KV-cache quantization to run within 4 GB VRAM / 8 GB RAM constraints alongside a 100-point automated health audit suite.
* **B2B Pipeline & Automated Browser Workflows:** Developed a SQLite-backed 104-studio CRM and Gmail API (HTTPS 443) dispatch/triage pipeline with out-of-office filtering, plus a Playwright/Python ATS workflow (`Precision ATS Solver`) and multi-exchange crypto spread telemetry monitor (`ccxt` across Kraken, Coinbase, and Binance.US).

## Technical Skills Block (Verified in Production)
* **Languages & Frameworks:** Python 3.11, PowerShell 5.1, GLSL (OpenGL 3.3), JavaScript/HTML5/CSS3, SQL (SQLite), Flask, Gunicorn
* **AI, Media & Cloud:** Ollama (4-bit/8-bit KV quantization), Google GenAI SDK (`google-genai`), ModernGL, FFmpeg/FFprobe, Playwright, Render, DigitalOcean, Git/GitHub Actions CI, Model Context Protocol (MCP)
* **Commerce & APIs:** Stripe API, Shopify Admin/Liquid, Printify REST API, YouTube Data API v3, Gmail OAuth 2.0, `ccxt`
"""

with open(RES_MD, "w", encoding="utf-8", newline="\n") as f:
    f.write(clean_md)
print(f"  [CLEANED MD]   {RES_MD}")

try:
    import docx
    doc = docx.Document()
    doc.add_heading("Thomas Toomer - Verified AI & Systems Engineering Experience", level=1)
    for ln in clean_md.splitlines():
        if ln.startswith("## "):
            doc.add_heading(ln[3:], level=2)
        elif ln.startswith("* "):
            doc.add_paragraph(ln[2:].replace("**", "").replace("`", ""), style="List Bullet")
    doc.save(RES_DOCX)
    print(f"  [CLEANED DOCX] {RES_DOCX}")
except Exception as ex:
    print(f"  [DOCX SKIP]    {ex}")
