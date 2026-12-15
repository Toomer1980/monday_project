import json
import os
import sys
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
SHORT_CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?cat=merch&src=yt_shorts"
CORE_CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=yt_republicize"


def get_yt():
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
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
        td["token"] = creds.token
        with open(TOK_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return build("youtube", "v3", credentials=creds)


def main():
    limit_n = 10
    for arg in sys.argv[1:]:
        if arg.isdigit():
            limit_n = max(1, min(25, int(arg)))

    print("=" * 74)
    print(f" RE-PUBLICIZING TOP {limit_n} SHORTS WITH UPDATED CATALOG LINKS")
    print("=" * 74)

    yt = get_yt()
    ch_items = yt.channels().list(part="id,snippet,contentDetails", mine=True).execute().get("items") or []
    if not ch_items or ch_items[0].get("id") != PRIMARY_CH:
        print(f"[ABORT] Expected channel {PRIMARY_CH}, got {ch_items[0].get('id') if ch_items else 'None'}")
        sys.exit(1)

    uploads_pl = ((ch_items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    vids = []
    page_tok = None
    while len(vids) < 60:
        resp = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=page_tok).execute()
        for it in resp.get("items") or []:
            vid = (it.get("contentDetails") or {}).get("videoId")
            if vid:
                vids.append(vid)
        page_tok = resp.get("nextPageToken")
        if not page_tok:
            break

    details = []
    for i in range(0, len(vids), 50):
        chunk = vids[i:i + 50]
        details.extend(yt.videos().list(part="snippet,status,contentDetails,statistics", id=",".join(chunk)).execute().get("items") or [])

    # Rank Shorts / short-form clips first by viewCount so top 10 are prioritized
    def rank_key(v):
        title = ((v.get("snippet") or {}).get("title") or "").lower()
        is_short = 1 if ("#shorts" in title or "short" in title) else 0
        views = int(((v.get("statistics") or {}).get("viewCount") or 0))
        return (is_short, views)

    ranked = sorted(details, key=rank_key, reverse=True)[:limit_n]
    published_cnt, desc_cnt = 0, 0

    for idx, v in enumerate(ranked, 1):
        vid = v["id"]
        sn = v.get("snippet") or {}
        st = v.get("status") or {}
        title = sn.get("title") or f"Oracle Systems Short #{idx}"
        desc = sn.get("description") or ""
        priv = st.get("privacyStatus", "private")

        if priv != "public":
            yt.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}).execute()
            published_cnt += 1
            priv = "public"

        link_block = (
            f"\n\n---\nOracle Systems // Collector Merch & 4D Vault:\n"
            f"Shop Merch & Codex Drops: {SHORT_CATALOG_URL}\n"
            f"Full Catalog & 4K Vault: {CORE_CATALOG_URL}\n"
            f"Stay in the light and you'll be alright."
        )
        if "src=yt_shorts" not in desc:
            new_desc = (desc.strip() + link_block)[:4900]
            yt.videos().update(
                part="snippet",
                body={
                    "id": vid,
                    "snippet": {
                        "title": title,
                        "description": new_desc,
                        "categoryId": sn.get("categoryId", "22"),
                        "tags": sn.get("tags") or ["Shorts", "OracleSystems", "432Hz", "4D", "CodexDrop"],
                    },
                },
            ).execute()
            desc_cnt += 1

        views = (v.get("statistics") or {}).get("viewCount", "0")
        print(f"  [{idx:02d}/{limit_n:02d}] https://youtu.be/{vid} | status={priv:<6} | views={str(views):<4} | {title[:42]}")

    print("-" * 74)
    print(f" [DONE] Top {len(ranked)} Shorts Public/Active | NewlyPublicized={published_cnt} | LinksUpdated={desc_cnt}")
    print("=" * 74)


if __name__ == "__main__":
    main()
