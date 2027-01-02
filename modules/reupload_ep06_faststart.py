import json
import os
import shutil
import socket
import subprocess
import sys
import time
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK_FP = os.path.join(ROOT, "config", "youtube_token.json")
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
SRC_MP4 = os.path.join(VAULT_DIR, "Week_06_Sovereign_Alignment.mp4")
FAST_MP4 = os.path.join(VAULT_DIR, "Week_06_Sovereign_Alignment_faststart.mp4")
THUMB_FP = os.path.join(VAULT_DIR, "thumbnails", "Week_06_Sovereign_Alignment_THUMB.png")
STALLED_ID = "AgTOPUkW_qM"
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog?src=yt_channel"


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


def inspect_and_remux():
    if not os.path.exists(SRC_MP4):
        print(f"[ABORT] Missing 4K master: {SRC_MP4}")
        sys.exit(1)

    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if ffprobe:
        out = subprocess.check_output(
            [ffprobe, "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate",
             "-of", "default=noprint_wrappers=1", SRC_MP4],
            text=True,
        )
        print("  [FFPROBE WEEK_06]\n    " + "\n    ".join(out.strip().splitlines()))

    upload_fp = SRC_MP4
    if ffmpeg:
        print("  [REMUX] Copying streams with -movflags +faststart for instant YouTube 4K ingestion...")
        r = subprocess.run(
            [ffmpeg, "-y", "-i", SRC_MP4, "-c", "copy", "-movflags", "+faststart", FAST_MP4],
            capture_output=True, text=True,
        )
        if r.returncode == 0 and os.path.exists(FAST_MP4) and os.path.getsize(FAST_MP4) > 5_000_000:
            upload_fp = FAST_MP4
            print(f"  [PASS] Faststart master ready ({round(os.path.getsize(FAST_MP4)/1048576, 1)} MB)")
        else:
            print("  [WARN] Faststart remux skipped; uploading original MP4.")
    return upload_fp


def main():
    yt = get_yt()
    vr = yt.videos().list(part="status,processingDetails,contentDetails", id=STALLED_ID).execute().get("items") or []
    if vr:
        v = vr[0]
        ps = (v.get("processingDetails") or {}).get("processingStatus")
        df = (v.get("contentDetails") or {}).get("definition")
        print(f"[CHECK {STALLED_ID}] def={df} | procStatus={ps}")
        if ps == "succeeded" and df == "hd" and "--force" not in sys.argv:
            print("[OK] Episode 06 finished HD/4K processing on YouTube! No re-upload needed.")
            return

    if "--execute" not in sys.argv:
        print("[DRY-RUN] Re-run with --execute to privatize AgTOPUkW_qM and upload a faststart 4K Episode 06.")
        return

    upload_fp = inspect_and_remux()

    # Privatize stalled video first
    try:
        yt.videos().update(part="status", body={"id": STALLED_ID, "status": {"privacyStatus": "private"}}).execute()
        print(f"  [PRIVATIZED] Set stalled copy {STALLED_ID} -> private")
    except Exception as ex:
        print(f"  [WARN] Could not privatize {STALLED_ID}: {str(ex)[:120]}")

    title = "4K UHD 4D Sovereign Alignment (432Hz Binaural Resonance) // Episode 06"
    desc = (
        "Native 3840x2160 4K UHD 4D polytope harmonic visual + 432Hz stereo binaural alignment.\n\n"
        f"Oracle Systems Live Storefront & Collector Drops:\n{CATALOG_URL}\n"
        "B2B 4K VFX & Custom Pipeline Inquiries: ttoomer1027@gmail.com\n"
        "Stay in the light and you'll be alright."
    )

    socket.setdefaulttimeout(180)
    media = MediaFileUpload(upload_fp, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": desc,
                "categoryId": "22",
                "tags": ["4K", "432Hz", "Binaural", "4D", "SacredGeometry", "OracleSystems"],
            },
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        },
        media_body=media,
    )

    resp = None
    retries = 0
    while resp is None:
        try:
            status, resp = req.next_chunk(num_retries=5)
            retries = 0
            if status:
                print(f"  Upload progress: {int(status.progress() * 100)}%")
        except Exception as ex:
            retries += 1
            if retries > 12:
                raise
            wait = min(60, 5 * retries)
            print(f"  [YT RETRY {retries}/12] {type(ex).__name__}: waiting {wait}s...")
            time.sleep(wait)

    new_id = resp["id"]
    print(f"[PASS] Clean 4K Episode 06 Published -> https://youtu.be/{new_id}")
    if os.path.exists(THUMB_FP):
        try:
            yt.thumbnails().set(videoId=new_id, media_body=MediaFileUpload(THUMB_FP, mimetype="image/png")).execute()
            print(f"[PASS] Attached HD thumbnail: {os.path.basename(THUMB_FP)}")
        except Exception as ex:
            print(f"[WARN] Thumbnail attach: {str(ex)[:120]}")

    if os.path.exists(FAST_MP4):
        os.remove(FAST_MP4)


if __name__ == "__main__":
    main()
