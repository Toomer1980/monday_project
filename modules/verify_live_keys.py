import json
import os
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.x_oauth2_client import get_valid_access_token, is_x_oauth2_ready  # noqa: E402

ENV_FP = os.path.join(ROOT, ".env")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
GI_FP = os.path.join(ROOT, ".gitignore")


def ensure_gitignore():
    existing = open(GI_FP, encoding="utf-8-sig", errors="replace").read() if os.path.exists(GI_FP) else ""
    needed = ["config/x_oauth2_token.json", "config/*token*.json"]
    add = [p for p in needed if p not in existing]
    if add:
        with open(GI_FP, "a", encoding="utf-8", newline="\n") as f:
            f.write("\n# OAuth Token Protection\n" + "\n".join(add) + "\n")


def load_env_map():
    env = {}
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


ensure_gitignore()
env = load_env_map()

print("=" * 68)
print(" SOVEREIGNCORE FULL LIVE INTEGRATION CHECK")
print("=" * 68)

# 1. X OAuth 2.0 (Auto-Refreshing)
if not is_x_oauth2_ready():
    print("[SKIP] X OAuth2  : config/x_oauth2_token.json not found")
else:
    try:
        tok = get_valid_access_token()
        r = requests.get("https://api.x.com/2/users/me", headers={"Authorization": "Bearer " + tok}, timeout=15)
        if r.status_code == 200:
            d = r.json().get("data") or {}
            print(f"[PASS] X OAuth2  : HTTP 200 | @{d.get('username')} (id={d.get('id')})")
        else:
            print(f"[FAIL] X OAuth2  : HTTP {r.status_code} | {r.text[:140]}")
    except Exception as ex:
        print(f"[FAIL] X OAuth2  : {ex}")

# 2. Printify API Token & Shop ID
pt, psid = env.get("PRINTIFY_API_TOKEN", ""), env.get("PRINTIFY_SHOP_ID", "")
if not pt:
    print("[SKIP] Printify  : PRINTIFY_API_TOKEN not set (run modules\\save_printify_from_clipboard.py)")
else:
    try:
        r = requests.get(
            "https://api.printify.com/v1/shops.json",
            headers={"Authorization": "Bearer " + pt, "User-Agent": "OracleSystems/1.0"},
            timeout=15,
        )
        if r.status_code == 200:
            shops = r.json() if isinstance(r.json(), list) else []
            ids = {str(s.get("id")): s.get("title", "Unnamed") for s in shops}
            if psid and psid in ids:
                print(f"[PASS] Printify  : HTTP 200 | Shop ID {psid} verified ({ids[psid]})")
            else:
                print(f"[WARN] Printify  : Token valid (HTTP 200) | Available Shops: {ids}")
        else:
            print(f"[FAIL] Printify  : HTTP {r.status_code} | {r.text[:140]}")
    except Exception as ex:
        print(f"[FAIL] Printify  : {ex}")

# 3. Instagram Graph API
ig_id, ig_tok = env.get("IG_USER_ID", ""), env.get("IG_ACCESS_TOKEN", "")
if not (ig_id and ig_tok):
    print("[SKIP] Instagram : IG_USER_ID / IG_ACCESS_TOKEN not set yet")
else:
    try:
        r = requests.get(
            f"https://graph.facebook.com/v21.0/{ig_id}",
            params={"fields": "id,username", "access_token": ig_tok},
            timeout=15,
        )
        if r.status_code == 200:
            j = r.json()
            print(f"[PASS] Instagram : HTTP 200 | @{j.get('username', 'OK')} (id={j.get('id')})")
        else:
            print(f"[FAIL] Instagram : HTTP {r.status_code} | {r.text[:140]}")
    except Exception as ex:
        print(f"[FAIL] Instagram : {ex}")

# 4. YouTube Public Channel Check (confirm Week_06 4K live + legacy hidden)
if os.path.exists(YT_TOK):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        td = json.load(open(YT_TOK, encoding="utf-8-sig"))
        creds = Credentials(
            token=td.get("token"),
            refresh_token=td.get("refresh_token"),
            token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
            client_id=td.get("client_id"),
            client_secret=td.get("client_secret"),
            scopes=td.get("scopes"),
        )
        if creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        ch = (yt.channels().list(part="contentDetails,snippet", mine=True).execute().get("items") or [{}])[0]
        upl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        items = yt.playlistItems().list(part="contentDetails", playlistId=upl, maxResults=50).execute().get("items") or []
        vids = [it["contentDetails"]["videoId"] for it in items if it.get("contentDetails", {}).get("videoId")]
        pub = []
        if vids:
            vr = yt.videos().list(part="snippet,status", id=",".join(vids[:50])).execute().get("items") or []
            pub = [v for v in vr if (v.get("status") or {}).get("privacyStatus") == "public"]
        print(f"[PASS] YouTube   : Channel={ch.get('id')} | Total={len(vids)} | Public={len(pub)}")
        for v in pub[:5]:
            print(f"       LIVE -> https://youtu.be/{v['id']} | {(v.get('snippet') or {}).get('title','')[:52]}")
    except Exception as ex:
        print(f"[WARN] YouTube   : {str(ex)[:140]}")

print("-" * 68)
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "backup_off_onedrive.py")], cwd=ROOT)
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "short_syndicator_x_reels.py"), "--publish"], cwd=ROOT)
print("=" * 68)
