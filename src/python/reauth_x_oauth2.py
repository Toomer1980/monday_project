_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import base64
import getpass
import hashlib
import os
import secrets
import subprocess
import sys
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from modules.x_oauth2_client import save_token_data, TOKEN_URL  # noqa: E402

ENV_FP = os.path.join(ROOT, ".env")
REDIRECT_URI = "http://127.0.0.1:8765/callback"
SCOPES = "tweet.read tweet.write users.read offline.access"


def load_env():
    env = {}
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def upsert_env(updates):
    lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
    for key, val in updates.items():
        if not val:
            continue
        hit = False
        for i, ln in enumerate(lines):
            if ln.strip().startswith(key + "="):
                lines[i] = f"{key}={val}"
                hit = True
                break
        if not hit:
            lines.append(f"{key}={val}")
    with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def read_secret_from_clipboard():
    raw = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], text=True
    , creationflags=_NO_WIN_FLAG)
    sec = "".join(raw.split())
    if any(bad in sec.lower() for bad in ("python", ".py", "--secret", "http://", "https://", "set-location")):
        print("[ABORT] Clipboard still holds a command or URL, not the X OAuth 2.0 Client Secret.")
        print("        Scroll down to 'OAuth 2.0 keys' in X Developer Console, copy the Client Secret, then re-run.")
        sys.exit(1)
    if len(sec) < 30 or len(sec) > 80:
        print(f"[ABORT] Unexpected Client Secret length ({len(sec)}). X OAuth 2.0 Client Secrets are typically ~50 chars.")
        sys.exit(1)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ''"], capture_output=True, creationflags=_NO_WIN_FLAG)
    return sec


def main():
    env = load_env()
    print("=== X OAUTH 2.0 PKCE SETUP (SILENT CLIPBOARD / NO-ECHO MODE) ===")
    cid_cur = env.get("X_CLIENT_ID", "")
    cid_in = "".join(input(f"  1) X Client ID (Enter to keep '{cid_cur[:10]}...'): ").split())
    cid = cid_in or cid_cur
    if not cid:
        print("[ABORT] Client ID is required.")
        sys.exit(1)

    if "--secret-from-clipboard" in sys.argv:
        mode = "c"
    else:
        mode = input("  2) X Client Secret [c=Copy now & read silently, m=Masked type, Enter=Keep saved]: ").strip().lower()

    if mode == "c":
        input("  -> Now click Copy on your OAuth 2.0 Client Secret in X Console, then press Enter here...")
        csec = read_secret_from_clipboard()
        print(f"  [OK] Captured Client Secret silently (len={len(csec)}) and wiped clipboard.")
    elif mode == "m":
        csec = "".join(getpass.getpass("  Paste/type X Client Secret (hidden): ").split())
        if not csec:
            csec = env.get("X_CLIENT_SECRET", "")
    else:
        csec = env.get("X_CLIENT_SECRET", "")
        print("  [OK] Keeping existing saved X Client Secret.")

    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    state = secrets.token_urlsafe(16)
    result = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            qs = urllib.parse.parse_qs(parsed.query)
            result["code"] = (qs.get("code") or [""])[0]
            result["state"] = (qs.get("state") or [""])[0]
            result["error"] = (qs.get("error") or [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h2>X OAuth 2.0 authorized. Return to PowerShell.</h2></body></html>")

        def log_message(self, format, *args):
            return

    auth_url = "https://x.com/i/oauth2/authorize?" + urllib.parse.urlencode({
        "response_type": "code",
        "client_id": cid,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })

    srv = HTTPServer(("127.0.0.1", 8765), CallbackHandler)
    print("\nOpening X authorization page in your browser...")
    webbrowser.open(auth_url)

    while "code" not in result and "error" not in result:
        srv.handle_request()
    srv.server_close()

    if result.get("error") or not result.get("code"):
        print("[FAIL] Authorization failed:", result)
        sys.exit(1)
    if result.get("state") != state:
        print("[FAIL] State mismatch.")
        sys.exit(1)

    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "code": result["code"],
        "grant_type": "authorization_code",
        "client_id": cid,
        "redirect_uri": REDIRECT_URI,
        "code_verifier": verifier,
    }
    if csec:
        basic = base64.b64encode(f"{cid}:{csec}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = "Basic " + basic

    r = requests.post(TOKEN_URL, headers=headers, data=data, timeout=20)
    if r.status_code != 200:
        print(f"[FAIL] Token exchange HTTP {r.status_code}: {r.text[:200]}")
        sys.exit(1)

    # Save to .env ONLY after X confirms the secret is valid
    upsert_env({"X_CLIENT_ID": cid, "X_CLIENT_SECRET": csec})
    tok = r.json()
    save_token_data({
        "access_token": tok["access_token"],
        "refresh_token": tok.get("refresh_token", ""),
        "expires_at": int(time.time()) + int(tok.get("expires_in", 7200)),
        "scope": tok.get("scope", SCOPES),
        "client_id": cid,
        "client_secret": csec,
    })
    print("[OK] Saved auto-refreshing OAuth 2.0 token -> config/x_oauth2_token.json")

    me = requests.get("https://api.x.com/2/users/me", headers={"Authorization": "Bearer " + tok["access_token"]}, timeout=15)
    if me.status_code == 200:
        d = me.json().get("data") or {}
        print(f"[PASS] X OAuth 2.0 Live -> @{d.get('username')} (id={d.get('id')})")
    else:
        print(f"[WARN] Token saved, /users/me HTTP {me.status_code}")

    subprocess.run([sys.executable, os.path.join(ROOT, "modules", "backup_off_onedrive.py")], cwd=ROOT)


if __name__ == "__main__":
    main()
