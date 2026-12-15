import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from modules import revenue_streams_hub as hub
hub.app.run(host='127.0.0.1', port=8010, debug=False, use_reloader=False, threaded=True)
