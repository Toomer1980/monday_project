import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.revenue_streams_hub import app  # noqa: E402

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8010"))
    app.run(host="0.0.0.0", port=port, debug=False)