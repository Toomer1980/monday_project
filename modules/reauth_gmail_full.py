import json
import os
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
YT_FP = os.path.join(ROOT, "config", "youtube_token.json")

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "google-auth-oauthlib"])
    from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

td = json.load(open(TOK_FP, encoding="utf-8-sig")) if os.path.exists(TOK_FP) else {}
if not (td.get("client_id") and td.get("client_secret")) and os.path.exists(YT_FP):
    yt = json.load(open(YT_FP, encoding="utf-8-sig"))
    td["client_id"] = yt.get("client_id", "")
    td["client_secret"] = yt.get("client_secret", "")

if not (td.get("client_id") and td.get("client_secret")):
    print("[ABORT] Missing Google OAuth client_id/client_secret in config/gmail_token.json")
    sys.exit(1)

cfg = {
    "installed": {
        "client_id": td["client_id"],
        "client_secret": td["client_secret"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": td.get("token_uri") or "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"],
    }
}

print("=== OPENING GOOGLE SIGN-IN FOR GMAIL 443 (SEND + READ + MODIFY) ===")
creds = InstalledAppFlow.from_client_config(cfg, SCOPES).run_local_server(
    port=0, access_type="offline", prompt="consent"
)

td["token"] = creds.token
if creds.refresh_token:
    td["refresh_token"] = creds.refresh_token
td["token_uri"] = cfg["installed"]["token_uri"]
td["scopes"] = SCOPES

with open(TOK_FP, "w", encoding="utf-8", newline="\n") as f:
    json.dump(td, f, indent=2)

r = requests.get(
    "https://gmail.googleapis.com/gmail/v1/users/me/profile",
    headers={"Authorization": "Bearer " + creds.token},
    timeout=15,
)
if r.status_code == 200:
    print(f"[PASS] Gmail 443 Verified -> {r.json().get('emailAddress')} | RefreshToken={'YES' if td.get('refresh_token') else 'NO'}")
else:
    print(f"[FAIL] Gmail 443 HTTP {r.status_code}: {r.text[:180]}")
