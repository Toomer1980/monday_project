import os

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
TOK_P = os.path.join(PDIR, "config", "youtube_token.json")
PUB_P = os.path.join(PDIR, "config", "public_url.txt")


def main():
    pub = open(PUB_P, "r", encoding="utf-8").read().strip().rstrip("/") if os.path.exists(PUB_P) else "https://oraclesystemsllc.com"
    if not os.path.exists(TOK_P):
        print("[WRITING 4D/5D] YouTube token missing; skipped live description sync.")
        return
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(TOK_P)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        ch = yt.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items") or []
        if not items:
            return
        pl_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        vids = yt.playlistItems().list(part="snippet", playlistId=pl_id, maxResults=20).execute().get("items") or []

        updated = 0
        for it in vids:
            vid = it["snippet"]["resourceId"]["videoId"]
            vinfo = (yt.videos().list(part="snippet", id=vid).execute().get("items") or [])
            if not vinfo:
                continue
            snip = vinfo[0]["snippet"]
            snip["description"] = (
                "ORACLE SYSTEMS LLC // LIVE 4D TESSERACT & 5D MOBIUS TAROT PORTAL\n"
                "Step inside the live interactive 4D Tesseract and 5D Mobius WebGL Tarot Portal, draw from our 10-card ray-traced obsidian and gold deck with warm studio narration, and unlock instant Stripe-verified delivery:\n\n"
                f"-- LIVE 4D TESSERACT & 5D MOBIUS PORTAL:\n{pub}/store\n\n"
                f"-- $15 4D/5D CREATOR ASSET PACK (Tesseract + Mobius Loops & 2K QHD Templates):\n{pub}/go/assetpack15?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n\n"
                f"-- $15/MO SOVEREIGN 5D MEMBER VAULT (Full-Length 1080p Readings + 432Hz Drops):\n{pub}/go/vaultsub15?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n\n"
                f"-- $49 CUSTOM PERSONALIZED 5D AURA CINEMA READING:\n{pub}/go/auravideo49?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n\n"
                f"-- $1,500 TURNKEY 4D/5D CREATOR STACK & $49,999 PRO_NODE:\n{pub}/go/fullstorefront?utm_source=youtube&utm_medium=desc&utm_campaign={vid}\n\n"
                "Comment I CLAIM THIS 5D ALIGNMENT below to lock in the shift.\n"
                "#4DTesseract #5DMobius #TarotReading #OracleSystems #QuantumAlignment #Shorts"
            )
            yt.videos().update(part="snippet", body={"id": vid, "snippet": snip}).execute()
            updated += 1
        print(f"[WRITING 4D/5D PASS] Upgraded live YouTube 4D/5D descriptions across {updated} video(s) -> {pub}/store")
    except Exception as ex:
        print(f"[WRITING 4D/5D NOTE] {ex}")


if __name__ == "__main__":
    main()
