import json
import os
from datetime import datetime, timezone
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
TOKEN_FP = os.path.join(ROOT, "config", "youtube_token.json")
OUT_JSON = os.path.join(ROOT, "reports", "youtube_analytics_live.json")


def categorize(title: str) -> str:
    tl = (title or "").lower()
    if "codex" in tl or "cdx-" in tl:
        return "codex_drops"
    if "tarot" in tl:
        return "tarot_shorts"
    if "week " in tl or "sovereign alignment" in tl:
        return "vault_4d"
    return "other"


def main():
    if not os.path.exists(TOKEN_FP):
        print("[YT ANALYTICS] Missing youtube_token.json")
        return
    td = json.load(open(TOKEN_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOKEN_FP, "w", encoding="utf-8", newline="\n"), indent=2)

    yt = build("youtube", "v3", credentials=creds)
    ch_resp = yt.channels().list(part="snippet,contentDetails,statistics", mine=True).execute()
    ch = (ch_resp.get("items") or [{}])[0]
    cid = ch.get("id")
    if cid != PRIMARY_CH:
        print(f"[YT ANALYTICS ABORT] Channel {cid} != {PRIMARY_CH}")
        return

    ch_stats = ch.get("statistics") or {}
    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    vids = []
    if uploads_pl:
        pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=30).execute().get("items") or []
        vids = [it["contentDetails"]["videoId"] for it in pl_items if it.get("contentDetails", {}).get("videoId")]

    videos = []
    buckets = {"codex_drops": {"videos": 0, "views": 0}, "vault_4d": {"videos": 0, "views": 0}, "tarot_shorts": {"videos": 0, "views": 0}, "other": {"videos": 0, "views": 0}}
    tot_views, tot_likes, tot_comments = 0, 0, 0

    if vids:
        vresp = yt.videos().list(part="snippet,statistics,status", id=",".join(vids)).execute().get("items") or []
        for v in vresp:
            sn = v.get("snippet") or {}
            st = v.get("statistics") or {}
            priv = (v.get("status") or {}).get("privacyStatus", "public")
            vw = int(st.get("viewCount") or 0)
            lk = int(st.get("likeCount") or 0)
            cm = int(st.get("commentCount") or 0)
            cat = categorize(sn.get("title", ""))
            tot_views += vw
            tot_likes += lk
            tot_comments += cm
            buckets[cat]["videos"] += 1
            buckets[cat]["views"] += vw
            videos.append({
                "id": v["id"],
                "title": sn.get("title", "")[:72],
                "category": cat,
                "privacy": priv,
                "views": vw,
                "likes": lk,
                "comments": cm,
                "published_at": (sn.get("publishedAt") or "")[:10],
            })

    videos.sort(key=lambda x: x["views"], reverse=True)
    top_v = videos[0] if videos else {}
    report = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "channel_id": cid,
        "subscribers": int(ch_stats.get("subscriberCount") or 0),
        "channel_total_views": int(ch_stats.get("viewCount") or tot_views),
        "video_count": len(videos),
        "tracked_views": tot_views,
        "tracked_likes": tot_likes,
        "tracked_comments": tot_comments,
        "buckets": buckets,
        "top_video": {"id": top_v.get("id", ""), "title": top_v.get("title", ""), "views": top_v.get("views", 0)},
        "recent_top5": videos[:5],
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(report, open(OUT_JSON, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[YT ANALYTICS LIVE] Channel={cid} | Videos={report['video_count']} | Views={report['tracked_views']} | Likes={report['tracked_likes']} | Subs={report['subscribers']} | Top='{top_v.get('title', '')[:42]}' ({top_v.get('views', 0)} views)")


if __name__ == "__main__":
    main()