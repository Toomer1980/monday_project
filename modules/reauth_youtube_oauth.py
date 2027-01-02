import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG_DIR = os.path.join(ROOT, "config")
YT_TOK = os.path.join(CFG_DIR, "youtube_token.json")

SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

def main():
    from google_auth_oauthlib.flow import InstalledAppFlow
    td = json.load(open(YT_TOK, encoding="utf-8-sig")) if os.path.exists(YT_TOK) else {}
    cid = td.get("client_id")
    csec = td.get("client_secret")
    if cid and csec:
        client_cfg = {
            "installed": {
                "client_id": cid,
                "client_secret": csec,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        }
        flow = InstalledAppFlow.from_client_config(client_cfg, SCOPES)
    else:
        cands = [os.path.join(CFG_DIR, f) for f in os.listdir(CFG_DIR) if "client_secret" in f.lower() and f.endswith(".json")]
        if not cands:
            print("  [ERROR] No YouTube OAuth client_secret JSON found in config/.")
            sys.exit(1)
        flow = InstalledAppFlow.from_client_secrets_file(cands[0], SCOPES)

    print("  [BROWSER] Opening Google sign-in -- sign into the account owning channel UCa-c8zShp_fB8o36nG2zolA and click Allow...")
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    out = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri or "https://oauth2.googleapis.com/token",
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes or SCOPES),
    }
    with open(YT_TOK, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
    print(f"  [PASS] Fresh YouTube OAuth refresh_token saved -> {YT_TOK}")

if __name__ == "__main__":
    main()
