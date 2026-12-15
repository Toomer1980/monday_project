import json
import os
import subprocess
import sys
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")


def main():
    print("=" * 74)
    print(" YOUTUBE EPISODE 06 STATUS CHECK & AUTO-RECOVERY")
    print("=" * 74)
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
    yt = build("youtube", "v3", credentials=c)
    ch = (yt.channels().list(part="contentDetails", mine=True).execute().get("items") or [{}])[0]
    upl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    vids = [
        it["contentDetails"]["videoId"]
        for it in (yt.playlistItems().list(part="contentDetails", playlistId=upl, maxResults=6).execute().get("items") or [])
    ]

    public_ok = None
    public_stuck = None
    for v in (yt.videos().list(part="snippet,status,contentDetails,processingDetails,statistics", id=",".join(vids)).execute().get("items") or []):
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        pd = v.get("processingDetails") or {}
        sn = v.get("snippet") or {}
        stats = v.get("statistics") or {}
        priv = st.get("privacyStatus", "?")
        defn = cd.get("definition", "?")
        proc = pd.get("processingStatus", "?")
        title = sn.get("title", "")
        print(f"  [YT] {v['id']} | {priv:<8} | def={defn:<2} | proc={proc:<10} | views={stats.get('viewCount','0'):<4} | {title[:40]}")
        if priv == "public" and "episode 06" in title.lower():
            if proc == "succeeded" and defn == "hd":
                public_ok = v["id"]
            else:
                public_stuck = v["id"]

    if public_ok:
        print(f"\n  [PASS] Public 4K/HD Episode 06 is live and processed: https://youtu.be/{public_ok}")
    elif "--auto-reupload" in sys.argv:
        print(f"\n  [ACTION] No finished public HD Episode 06 found (stuck={public_stuck}). Triggering faststart re-upload...")
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "reupload_ep06_faststart.py"), "--execute"], cwd=ROOT)
    else:
        print(f"\n  [WARN] Episode 06 not yet HD/succeeded (stuck={public_stuck}). Re-run with --auto-reupload to fix.")
    print("=" * 74)


if __name__ == "__main__":
    main()
