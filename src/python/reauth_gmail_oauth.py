import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG_DIR = os.path.join(ROOT, "config")
GM_TOK = os.path.join(CFG_DIR, "gmail_token.json")
YT_TOK = os.path.join(CFG_DIR, "youtube_token.json")

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.modify",
]

def main():
    from google_auth_oauthlib.flow import InstalledAppFlow
    cid, csec = "", ""
    for fp in (GM_TOK, YT_TOK):
        if os.path.exists(fp):
            d = json.load(open(fp, encoding="utf-8-sig"))
            if d.get("client_id") and d.get("client_secret"):
                cid, csec = d["client_id"], d["client_secret"]
                break
    if cid and csec:
        flow = InstalledAppFlow.from_client_config({
            "installed": {
                "client_id": cid,
                "client_secret": csec,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        }, SCOPES)
    else:
        cands = [os.path.join(CFG_DIR, f) for f in os.listdir(CFG_DIR) if "client_secret" in f.lower() and f.endswith(".json")]
        if not cands:
            print("  [ERR] No OAuth client_secret JSON found in config/.")
            sys.exit(1)
        flow = InstalledAppFlow.from_client_secrets_file(cands[0], SCOPES)

    print("  [BROWSER] Opening Google sign-in -- select ttoomer1027@gmail.com and click Allow...")
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    out = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri or "https://oauth2.googleapis.com/token",
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes or SCOPES),
    }
    targets = [
        GM_TOK,
        r"C:\Users\toome\Desktop\SovereignCore\config\gmail_token.json",
        r"C:\SovereignCore_Backup\config\gmail_token.json",
        r"C:\SovereignCore_Vault\config\gmail_token.json",
    ]
    for tp in targets:
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        with open(tp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(out, f, indent=2)
    print("  [PASS] Fresh Gmail OAuth token saved & mirrored across OneDrive, Desktop, Backup & Vault!")

if __name__ == "__main__":
    main()
