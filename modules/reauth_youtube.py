import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "google-auth-oauthlib"])
    from google_auth_oauthlib.flow import InstalledAppFlow

td = json.load(open(TOK_FP, encoding="utf-8-sig"))
scopes = td.get("scopes") or [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
client_cfg = {
    "installed": {
        "client_id": td["client_id"],
        "client_secret": td["client_secret"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": td.get("token_uri") or "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"],
    }
}
print("=== OPENING GOOGLE OAUTH IN BROWSER TO REFRESH YOUTUBE TOKEN ===")
creds = InstalledAppFlow.from_client_config(client_cfg, scopes).run_local_server(port=0, access_type="offline", prompt="consent")
td["token"] = creds.token
if creds.refresh_token:
    td["refresh_token"] = creds.refresh_token
json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)
print("[YOUTUBE TOKEN REFRESHED] Saved to config/youtube_token.json")
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "youtube_self_auditor.py"), "--max-thumbs", "6"], cwd=ROOT)