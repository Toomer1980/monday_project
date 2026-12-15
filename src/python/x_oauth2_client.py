import base64
import json
import os
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "x_oauth2_token.json")
TOKEN_URL = "https://api.x.com/2/oauth2/token"


def load_token_data():
    if not os.path.exists(TOK_FP):
        return {}
    return json.load(open(TOK_FP, encoding="utf-8-sig"))


def save_token_data(data):
    os.makedirs(os.path.dirname(TOK_FP), exist_ok=True)
    with open(TOK_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)


def is_x_oauth2_ready():
    td = load_token_data()
    return bool(td.get("access_token") and td.get("client_id"))


def get_valid_access_token(force_refresh=False):
    td = load_token_data()
    if not td.get("access_token"):
        return ""
    now = int(time.time())
    if not force_refresh and td.get("expires_at", 0) > now + 300:
        return td["access_token"]
    rt = td.get("refresh_token", "")
    cid = td.get("client_id", "")
    csec = td.get("client_secret", "")
    if not (rt and cid):
        return td.get("access_token", "")

    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {"grant_type": "refresh_token", "refresh_token": rt, "client_id": cid}
    if csec:
        basic = base64.b64encode(f"{cid}:{csec}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = "Basic " + basic

    r = requests.post(TOKEN_URL, headers=headers, data=data, timeout=20)
    if r.status_code == 200:
        j = r.json()
        td["access_token"] = j["access_token"]
        if j.get("refresh_token"):
            td["refresh_token"] = j["refresh_token"]
        td["expires_at"] = now + int(j.get("expires_in", 7200))
        save_token_data(td)
        return td["access_token"]
    return td.get("access_token", "")


def post_tweet_oauth2(text):
    tok = get_valid_access_token()
    if not tok:
        return {"ok": False, "status": "MISSING_X_OAUTH2_TOKEN"}
    url = "https://api.x.com/2/tweets"
    r = requests.post(
        url,
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
        json={"text": text[:280]},
        timeout=20,
    )
    if r.status_code == 401:
        tok = get_valid_access_token(force_refresh=True)
        r = requests.post(
            url,
            headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
            json={"text": text[:280]},
            timeout=20,
        )
    if r.status_code in (200, 201):
        tid = (r.json().get("data") or {}).get("id", "")
        return {"ok": True, "tweet_id": tid, "url": f"https://x.com/i/web/status/{tid}"}
    return {"ok": False, "status": f"HTTP_{r.status_code}", "err": r.text[:180]}
