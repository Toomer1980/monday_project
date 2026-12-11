import json
import os
import sys
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")
SHORT_FP = os.path.join(ROOT, "deliverables", "viral_shorts", "Codex_Viral_CDX-001.mp4")
STATE_FP = os.path.join(ROOT, "data", "viral_shorts_uploaded.json")


def main():
    print("=" * 74)
    print(" [4/6] PUBLISHING UPGRADED VIRAL CODEX SHORT TO YOUTUBE")
    print("=" * 74)
    if not os.path.exists(SHORT_FP):
        print("  [SKIP] Codex_Viral_CDX-001.mp4 not built yet.")
        return
    state = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    if state.get("Codex_Viral_CDX-001"):
        print(f"  [OK] Already published -> https://youtu.be/{state['Codex_Viral_CDX-001']}")
        return

    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    c = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if c.refresh_token:
        c.refresh(Request())
        td["token"] = c.token
        json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    yt = build("youtube", "v3", credentials=c)
    body = {
        "snippet": {
            "title": "Only 144 Will Ever Exist // 4D Volumetric Codex Drop CDX-001 #Shorts",
            "description": (
                "Before observation, every symbol holds infinite states.\n\n"
                "Claim CDX-001 ($28, strictly capped at 144 units):\n"
                "https://sovereigncore-gateway.onrender.com/catalog?sku=CDX-001&src=yt_viral_short\n\n"
                "Full 4K 432Hz Master: https://youtu.be/GB62pokYJSs\n"
                "#Shorts #4DArt #SacredGeometry #Fibonacci #Streetwear #OracleSystems"
            ),
            "categoryId": "22",
            "tags": ["Shorts", "4DArt", "SacredGeometry", "Fibonacci", "Streetwear", "432Hz", "OracleSystems"],
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(SHORT_FP, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    state["Codex_Viral_CDX-001"] = vid
    json.dump(state, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"  [PASS] Published Viral Codex Short -> https://youtu.be/{vid}")


if __name__ == "__main__":
    main()
