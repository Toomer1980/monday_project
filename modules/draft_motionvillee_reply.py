import base64
import json
import os
import re
import sys
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GM_TOK = os.path.join(ROOT, "config", "gmail_token.json")
CAT_FP = os.path.join(ROOT, "config", "master_catalog_public.json")
DRAFT_TXT = os.path.join(ROOT, "deliverables", "motionvillee_reply_draft.txt")


def get_token():
    td = json.load(open(GM_TOK, encoding="utf-8-sig"))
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
        with open(GM_TOK, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return creds.token


def extract_body(payload):
    if not payload:
        return ""
    mime = payload.get("mimeType", "")
    data = (payload.get("body") or {}).get("data")
    if mime == "text/plain" and data:
        return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
    for part in (payload.get("parts") or []):
        txt = extract_body(part)
        if txt:
            return txt
    if data:
        raw = base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
        return re.sub(r"<[^>]+>", " ", raw)
    return ""


def find_studio_sku():
    sku, name, price = "animation_studio_4d_pack", "Studio-Grade 4K 4D-10D Geometric VFX & Reels Pack", 499
    if os.path.exists(CAT_FP):
        streams = json.load(open(CAT_FP, encoding="utf-8-sig")).get("streams") or []
        for s in streams:
            sk = str(s.get("sku", "")).lower()
            nm = str(s.get("name", "")).lower()
            if sk == "animation_studio_4d_pack" or ("animation" in nm and "4d" in nm) or "creator_4d_render_pack" in sk:
                sku = s.get("sku") or sku
                name = s.get("name") or name
                price = s.get("price_usd") or s.get("price") or price
                if sk == "animation_studio_4d_pack":
                    break
    return sku, name, price


def main():
    tok = get_token()
    hdrs = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

    print("=" * 72)
    print(" MOTIONVILLEE INBOUND INSPECTION & PAID-CLOSE DRAFT BUILDER")
    print("=" * 72)

    r = requests.get(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages",
        params={"q": "from:motionvillee.com", "maxResults": 5},
        headers=hdrs,
        timeout=20,
    ).json()
    msgs = r.get("messages") or []
    if not msgs:
        print("[WARN] No inbound messages found from motionvillee.com in current mailbox.")
        return

    mid = msgs[0]["id"]
    full = requests.get(
        f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{mid}",
        params={"format": "full"},
        headers=hdrs,
        timeout=20,
    ).json()

    thread_id = full.get("threadId", "")
    hm = {h["name"].lower(): h["value"] for h in (full.get("payload") or {}).get("headers", [])}
    sender = hm.get("reply-to") or hm.get("from") or "hello@motionvillee.com"
    subj = hm.get("subject") or "Turnkey Studio-Grade 4K 4D-10D Geometric VFX & Reels Pack"
    msg_id_hdr = hm.get("message-id", "")
    body_txt = extract_body(full.get("payload")).strip() or full.get("snippet", "")
    clean_preview = re.sub(r"\s+", " ", body_txt)[:360]

    auto_flags = [
        hm.get("auto-submitted", "").lower() not in ("", "no"),
        "auto" in hm.get("precedence", "").lower(),
        "thank you for connecting" in subj.lower(),
        "received your" in clean_preview.lower() or "auto" in clean_preview.lower(),
    ]
    is_auto = any(auto_flags)

    print(f"  [INBOUND] From     : {sender}")
    print(f"  [INBOUND] Subject  : {subj}")
    print(f"  [INBOUND] ThreadID : {thread_id}")
    print(f"  [INBOUND] Type     : {'LIKELY AUTO-ACK (Review before sending)' if is_auto else 'HUMAN REPLY (High Priority)'}")
    print(f"  [PREVIEW] {clean_preview}")
    print("-" * 72)

    sku, pack_name, price = find_studio_sku()
    catalog_url = f"https://sovereigncore-gateway.onrender.com/catalog?sku={sku}&src=b2b_motionvillee"
    yt_sample = "https://youtu.be/AgTOPUkW_qM"

    reply_subj = subj if subj.lower().startswith("re:") else f"Re: {subj}"
    reply_body = (
        "Hi Motionvillee team,\n\n"
        "Thanks for the quick connection. To save your producers back-and-forth, here is a live 4K UHD sample "
        "of our procedural 4D geometric visuals and harmonic audio master:\n"
        f"- 4K Live Sample: {yt_sample}\n\n"
        f"For client explainer and reels pipelines, our {pack_name} (${price}) includes commercial-rights 4K UHD "
        "masters delivered immediately via Stripe with zero licensing bottlenecks:\n"
        f"- Direct Studio Pack & Instant Checkout: {catalog_url}\n\n"
        "If you want a custom 15-second branded bumper rendered in your client's palette before grabbing a full pack, "
        "reply with two hex colors and I will turn a test clip around within 24 hours.\n\n"
        "Best,\n"
        "Thomas Toomer\n"
        "Oracle Systems\n"
    )

    os.makedirs(os.path.dirname(DRAFT_TXT), exist_ok=True)
    with open(DRAFT_TXT, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"To: {sender}\nSubject: {reply_subj}\n\n{reply_body}")
    print(f"  [SAVED TEXT] {DRAFT_TXT}")

    mime = MIMEText(reply_body, "plain", "utf-8")
    mime["To"] = sender
    mime["Subject"] = reply_subj
    if msg_id_hdr:
        mime["In-Reply-To"] = msg_id_hdr
        mime["References"] = msg_id_hdr
    raw_b64 = base64.urlsafe_b64encode(mime.as_bytes()).decode("ascii")

    if "--send-live" in sys.argv:
        sr = requests.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers=hdrs,
            json={"raw": raw_b64, "threadId": thread_id},
            timeout=20,
        )
        if sr.status_code == 200:
            print(f"  [SENT LIVE] Reply delivered to {sender} (id={sr.json().get('id')})")
        else:
            print(f"  [FAIL SEND] HTTP {sr.status_code}: {sr.text[:160]}")
    else:
        dr = requests.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/drafts",
            headers=hdrs,
            json={"message": {"raw": raw_b64, "threadId": thread_id}},
            timeout=20,
        )
        if dr.status_code == 200:
            print(f"  [GMAIL DRAFT SAVED] Ready in Gmail Drafts (draft_id={dr.json().get('id')}) -> Review & send, or run with --send-live")
        else:
            print(f"  [WARN DRAFT] HTTP {dr.status_code}: {dr.text[:160]}")
    print("=" * 72)


if __name__ == "__main__":
    main()
