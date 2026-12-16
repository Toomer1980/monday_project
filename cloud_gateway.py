#!/usr/bin/env python3
"""
SovereignCore Cloud Gateway (Render Production Web Service)
- Entrypoint: gunicorn cloud_gateway:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
- Health Check: GET /api/health -> HTTP 200 JSON
- Unattended Audit Endpoint: GET /api/streams/status -> HTTP 200 JSON (streams_count + real stripe_key_mode)
- Public Catalog: GET /catalog (and /) -> Oracle Systems 4D/5D & SovereignCore Portfolio Storefront
"""

import html
import os
from datetime import datetime, timezone
from flask import Flask, jsonify

app = Flask(__name__)

BOOT_UTC = datetime.now(timezone.utc).isoformat()
SOVEREIGN_ENV = os.environ.get("SOVEREIGN_ENV", "production")
SIMULATION_MODE = os.environ.get("SIMULATION_MODE", "false")

CATALOG = [
    {
        "sku": "SC-4D-CREATOR",
        "name": "Turnkey 4D/5D Creator Stack",
        "tier": "Creator",
        "price_usd": 49,
        "summary": "Real-time WebGL/GLSL 4D/5D Mobius & Fibonacci-prime shader templates, 4K mastering pipeline, and automated short-form rendering suite.",
        "repo": "https://github.com/Toomer1980/sovereigncore-commerce",
    },
    {
        "sku": "SC-AURAVIDEO49",
        "name": "AuraVideo49 Cinema Mastering Pack",
        "tier": "Studio",
        "price_usd": 99,
        "summary": "Automated 4K/NVENC cinema mastering, 432Hz audio mastering, and 52-week YouTube API v3 metadata & publishing automation.",
        "repo": "https://github.com/Toomer1980/sovereigncore-commerce",
    },
    {
        "sku": "SC-PRONODE-AI",
        "name": "Oracle Pro_Node Local AI Stack",
        "tier": "Enterprise",
        "price_usd": 299,
        "summary": "Private local-first AI runtime (M.O.N.D.A.Y. & F.R.I.D.A.Y.) engineered for Ollama, PyTorch, and Whisper on constrained VRAM/RAM hardware.",
        "repo": "https://github.com/Toomer1980/monday_project",
    },
    {
        "sku": "SC-SWARM-UCB1",
        "name": "SovereignCore Autonomous UCB1 Swarm",
        "tier": "Enterprise",
        "price_usd": 499,
        "summary": "Closed-loop UCB1 multi-armed bandit learning swarm, multi-worker supervisors, crash-loop watchdogs, and 24/7 systemd cloud cutover.",
        "repo": "https://github.com/Toomer1980/sovereigncore-swarm",
    },
    {
        "sku": "SC-EREBUS-OBS",
        "name": "Erebus Signal Telemetry & QA Vault",
        "tier": "Enterprise",
        "price_usd": 349,
        "summary": "Cross-node observability, SQLite PRAGMA integrity off-cloud vaulting, pre-commit secret firewalls, and GitHub Actions CI verification.",
        "repo": "https://github.com/Toomer1980/erebus-telemetry",
    },
    {
        "sku": "SC-AIGIS-QUANT",
        "name": "A.I.G.I.S. Quantitative Spread & Treasury Engine",
        "tier": "Quant",
        "price_usd": 599,
        "summary": "Async WebSocket multi-exchange spread scanner (ccxt), paper-arb backtester, and Block10 cryptographic treasury reconciliation ledger.",
        "repo": "https://github.com/Toomer1980/aigis-quant-engine",
    },
]

REPOS = [
    ("monday_project", "M.O.N.D.A.Y. & SovereignCore OS (v1.0.0)"),
    ("erebus-telemetry", "Erebus Signal Telemetry & Observability (v1.0.0)"),
    ("sovereigncore-swarm", "Autonomous UCB1 Learning Swarm (v1.0.0)"),
    ("aigis-quant-engine", "A.I.G.I.S. Quant & Treasury Ledger (v1.0.0)"),
    ("sovereigncore-commerce", "4D/5D Commerce, B2B CRM & Media Engine (v1.0.0)"),
    ("sovereigncore-qa-vault", "QA Automation, DR Vault & Watchdog Suite (v1.0.0)"),
]


def detect_stripe_mode() -> str:
    for env_name in ("STRIPE_SECRET_KEY", "STRIPE_API_KEY", "STRIPE_KEY"):
        val = (os.environ.get(env_name) or "").strip()
        if val.startswith(("sk_live_", "rk_live_")):
            return "LIVE"
        if val.startswith(("sk_test_", "rk_test_")):
            return "TEST"
    return "UNCONFIGURED"


@app.route("/health")
@app.route("/api/health")
def api_health():
    return jsonify({
        "status": "ok",
        "service": "sovereigncore-gateway",
        "env": SOVEREIGN_ENV,
        "simulation_mode": SIMULATION_MODE,
        "stripe_key_mode": detect_stripe_mode(),
        "boot_utc": BOOT_UTC,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }), 200


@app.route("/api/streams/status")
def api_streams_status():
    mode = detect_stripe_mode()
    return jsonify({
        "status": "ok",
        "service": "sovereigncore-gateway",
        "env": SOVEREIGN_ENV,
        "streams_count": len(CATALOG),
        "verified_repos": len(REPOS),
        "stripe_key_mode": mode,
        "simulation_mode": SIMULATION_MODE,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }), 200


@app.route("/api/telemetry")
@app.route("/api/exec-telemetry")
def api_telemetry():
    return jsonify({
        "status": "ONLINE",
        "service": "sovereigncore-gateway",
        "organization": "Oracle Systems",
        "architect": "Thomas Toomer",
        "github_hub": "https://github.com/Toomer1980",
        "catalog_items": len(CATALOG),
        "verified_repositories": len(REPOS),
        "stripe_key_mode": detect_stripe_mode(),
        "boot_utc": BOOT_UTC,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }), 200


@app.route("/api/catalog")
def api_catalog():
    return jsonify({
        "status": "ok",
        "count": len(CATALOG),
        "items": CATALOG,
    }), 200


@app.route("/")
@app.route("/catalog")
@app.route("/store")
def catalog_page():
    cards = []
    for item in CATALOG:
        cards.append(
            "<div class='card'>"
            f"<div class='sku'>{html.escape(item['sku'])} &middot; {html.escape(item['tier'])}</div>"
            f"<h3>{html.escape(item['name'])}</h3>"
            f"<p>{html.escape(item['summary'])}</p>"
            "<div class='foot'>"
            f"<span class='price'>${item['price_usd']}</span>"
            f"<a class='btn' href='{html.escape(item['repo'])}' target='_blank' rel='noopener'>View Architecture &rarr;</a>"
            "</div>"
            "</div>"
        )

    repo_links = "".join(
        f"<li><a href='https://github.com/Toomer1980/{html.escape(r)}' target='_blank' rel='noopener'>"
        f"<code>{html.escape(r)}</code></a> &mdash; {html.escape(desc)}</li>"
        for r, desc in REPOS
    )

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Systems :: SovereignCore Gateway &amp; 4D/5D Catalog</title>
<style>
  :root {{ --bg:#050814; --panel:#0d1428; --border:#1e2b4d; --accent:#38bdf8; --ok:#22c55e; --text:#e2e8f0; --muted:#94a3b8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:32px 20px 60px; background:radial-gradient(circle at top,#0f1b38 0%,var(--bg) 55%); color:var(--text); font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }}
  .wrap {{ max-width:1080px; margin:0 auto; }}
  .hero {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:16px; border-bottom:1px solid var(--border); padding-bottom:20px; margin-bottom:28px; }}
  h1 {{ margin:0; font-size:28px; letter-spacing:.5px; color:#f8fafc; }}
  .badge {{ display:inline-flex; align-items:center; gap:8px; background:rgba(34,197,94,.12); border:1px solid rgba(34,197,94,.35); color:var(--ok); padding:6px 12px; border-radius:999px; font-size:13px; font-weight:700; }}
  .sub {{ color:var(--muted); margin:8px 0 0; font-size:14px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:18px; margin-bottom:32px; }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:20px; display:flex; flex-direction:column; justify-content:space-between; }}
  .sku {{ color:var(--accent); font-size:11.5px; font-weight:700; letter-spacing:.8px; text-transform:uppercase; margin-bottom:8px; }}
  .card h3 {{ margin:0 0 10px; font-size:18px; color:#f8fafc; }}
  .card p {{ margin:0 0 18px; font-size:13.5px; line-height:1.5; color:var(--muted); }}
  .foot {{ display:flex; justify-content:space-between; align-items:center; border-top:1px solid var(--border); padding-top:14px; }}
  .price {{ font-size:20px; font-weight:800; color:#f8fafc; }}
  .btn {{ color:var(--accent); text-decoration:none; font-size:13px; font-weight:700; }}
  .btn:hover {{ text-decoration:underline; }}
  .repos {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:20px 24px; }}
  .repos h2 {{ margin:0 0 12px; font-size:17px; color:#f8fafc; }}
  .repos ul {{ margin:0; padding-left:18px; line-height:1.8; font-size:13.5px; color:var(--muted); }}
  .repos a {{ color:var(--accent); text-decoration:none; }}
  .footer {{ margin-top:26px; font-size:12.5px; color:var(--muted); display:flex; flex-wrap:wrap; justify-content:space-between; gap:10px; }}
  .footer a {{ color:var(--accent); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>ORACLE SYSTEMS &middot; SOVEREIGNCORE GATEWAY</h1>
      <p class="sub">Autonomous Local AI, 4D/5D Creative Pipelines, Telemetry &amp; Self-Healing Infrastructure &mdash; Architected by Thomas Toomer</p>
    </div>
    <div class="badge">&#9679; GATEWAY ONLINE &middot; {html.escape(SOVEREIGN_ENV.upper())}</div>
  </div>
  <div class="grid">{''.join(cards)}</div>
  <div class="repos">
    <h2>Verified Public GitHub Architecture Hub (v1.0.0 Releases)</h2>
    <ul>{repo_links}</ul>
  </div>
  <div class="footer">
    <span>Contact: <a href="mailto:Toomer1980@gmail.com">Toomer1980@gmail.com</a> &middot; Oxford, NY</span>
    <span><a href="/api/health">API Health</a> &middot; <a href="/api/streams/status">Streams Status</a> &middot; <a href="/api/telemetry">Telemetry JSON</a> &middot; <a href="https://github.com/Toomer1980" target="_blank" rel="noopener">GitHub Hub</a></span>
  </div>
</div>
</body>
</html>"""
    return page, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
