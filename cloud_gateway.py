import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.revenue_streams_hub import app  # noqa: E402

_existing_rules = {r.rule for r in app.url_map.iter_rules()}
if "/api/health" not in _existing_rules:
    @app.route("/api/health")
    def _sovereign_render_health():
        return {"status": "ok", "service": "sovereigncore-gateway", "apex": "v5.1"}, 200
