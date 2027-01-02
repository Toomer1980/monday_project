import concurrent.futures
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urljoin
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

PUB_CAT = os.path.join(ROOT, "config", "master_catalog_public.json")
MAS_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
X_TOK = os.path.join(ROOT, "config", "x_oauth2_token.json")
ENV_FP = os.path.join(ROOT, ".env")
PROMO_STATE = os.path.join(ROOT, "data", "omni_promo_state.json")
REPORT_FP = os.path.join(ROOT, "reports", "omnichannel_juggernaut_status.json")

PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"
BINGE_PL_TITLE = "Oracle Systems // 4K 4D Volumetric Visuals & Codex Drops"

ENGAGEMENT_BLOCK = (
    "============================================================\n"
    "SUPPORT THE SIGNAL: LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!\n"
    "Drop a comment with what 4D geometry or frequency you want rendered next,\n"
    "SAVE this for focus/alignment, and SHARE it with a creator or studio.\n"
    "============================================================\n"
)

VALUE_LADDER_BLOCK = (
    ENGAGEMENT_BLOCK
    + "\n"
    + "ORACLE SYSTEMS LLC // SHOP ALL 4K VISUALS, COLLECTOR APPAREL & STUDIO PACKS\n"
    + f"- Limited Fibonacci Collector Tees (CDX-001 to CDX-006, $28-$47 ? Use code APEX10 for 10% OFF at https://d71auv-1c.myshopify.com):\n  {BASE_CAT}?cat=merch&src=omni_yt\n\n"
    + f"- Aura 4D Volumetric & 432Hz Starter Pack ($49, Instant Download):\n  {BASE_CAT}?cat=core&src=omni_yt\n\n"
    + f"- Studio Commercial 4K VFX Pack ($499, Full Agency Rights):\n  {BASE_CAT}?sku=animation_studio_4d_pack&src=omni_yt\n\n"
    + f"- Turnkey 4D Creator & Revenue Stack ($1,500):\n  {BASE_CAT}?sku=fullstorefront&src=omni_yt\n\n"
    + f"- Bespoke 4K Cinema 4D Master Suite ($2,500, Custom Brand Colors + Stems):\n  {BASE_CAT}?sku=bespoke_4k_cinema_suite&src=omni_yt\n\n"
    + f"- Sovereign Enterprise Autonomous Visual Pipeline ($5,000, White-Glove):\n  {BASE_CAT}?sku=sovereign_enterprise_retainer&src=omni_yt\n\n"
    + "Mastered in native 4K (BT.709) with broadcast -14 LUFS 48kHz stereo audio.\n"
    + "LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT -- Stay in the light.\n"
)

PROMO_SLOTS = [
    ("APEX10-LAUNCH", "LAUNCH OFFER: Take 10% OFF all capped Fibonacci Codex collector apparel (CDX-001 to CDX-006) with code APEX10 -> https://d71auv-1c.myshopify.com | 4K VFX Catalog -> https://sovereigncore-gateway.onrender.com/catalog\nLIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT! #Streetwear #4DArt"),
    ("CDX-001", f"Only 144 will ever exist. Collector Tee CDX-001 ($28, Vintage Black, printed in USA) is LIVE -> {BASE_CAT}?sku=CDX-001&src=x_omni\nLIKE, FOLLOW, SHARE, SAVE & COMMENT your size! #4DArt #Streetwear #SacredGeometry"),
    ("PACK-49", f"Upgrade your visuals instantly: 4K Volumetric 4D Geometry + 432Hz Starter Pack ($49 instant download) -> {BASE_CAT}?cat=core&src=x_omni\nPreview 4K: https://youtu.be/GB62pokYJSs\nLIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT! #4K #VFX"),
    ("CDX-002", f"Fibonacci Drop CDX-002 ($29, strictly capped at 233 units) -- Until a boundary folds flat ink across space. Claim now -> {BASE_CAT}?sku=CDX-002&src=x_omni\nLIKE, FOLLOW, SHARE, SAVE & COMMENT! #Fibonacci #OracleSystems"),
    ("VFX-499", f"Video & motion agencies: license native 3840x2160 4K volumetric 4D VFX loops + 432Hz beds ($499 commercial rights) -> {BASE_CAT}?sku=animation_studio_4d_pack&src=x_omni\nLIKE, FOLLOW, SHARE, SAVE & COMMENT! #MotionDesign #4KVFX"),
    ("CDX-003", f"Turning silent geometry into a living signal. Collector Drop CDX-003 ($31, Cap 377) is LIVE -> {BASE_CAT}?sku=CDX-003&src=x_omni\nLIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT! #Streetwear #4DArt"),
    ("SUITE-2500", f"Flagship Studio Offer: Bespoke 4K Cinema 4D VFX Master Suite ($2,500) -- 6 custom brand-hex 4K BT.709 loops + -14 LUFS stems -> {BASE_CAT}?sku=bespoke_4k_cinema_suite&src=x_omni\nLIKE, FOLLOW, SHARE, SAVE & COMMENT! #Cinema4K #VFX"),
    ("CDX-004", f"Travels through time at the speed of recognition. Limited Drop CDX-004 ($34, Cap 610) -> {BASE_CAT}?sku=CDX-004&src=x_omni\nLIKE, FOLLOW, SHARE, SAVE & COMMENT! #SacredGeometry #OracleSystems"),
    ("STACK-1500", f"Launch a complete automated 4K visual + Stripe storefront stack ($1,500 turnkey) -> {BASE_CAT}?sku=fullstorefront&src=x_omni\nLIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT! #CreatorEconomy #AI"),
    ("CDX-005", f"Inverting surface and meaning on one continuous edge. Mobius Drop CDX-005 ($39, Cap 987) -> {BASE_CAT}?sku=CDX-005&src=x_omni\nLIKE, FOLLOW, SHARE, SAVE & COMMENT! #Mobius #4DArt"),
    ("YT-4K-MASTER", f"Watch our native 4K UHD Volumetric 4D Tesseract Master (432Hz Cinema Audio): https://youtu.be/GB62pokYJSs\nShop all 118 products -> {BASE_CAT}?src=x_omni\nPlease LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT! #4KUHD #432Hz"),
    ("CDX-006", f"FINAL FIBONACCI APEX EDITION: CDX-006 ($47, Cap 1597) + White-Glove Enterprise Pipeline ($5,000) -> {BASE_CAT}?sku=CDX-006&src=x_omni\nLIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT! #OracleSystems #Streetwear"),
]

WAVE8_STUDIOS = [
    ("Frame", "https://frame.dk"),
    ("Mainframe North", "https://mainframe.co.uk"),
    ("Panoply", "https://panoply.co.uk"),
    ("MindsEye", "https://mindseye.london"),
    ("Found Studio", "https://found-studio.com"),
    ("Builders Club", "https://builders-club.com"),
    ("Aixsponza", "https://www.aixsponza.com"),
    ("Sehsucht", "https://sehsucht.de"),
    ("Woodblock", "https://woodblock.tv"),
    ("Bitt Animation", "https://bitt.tv"),
    ("Not To Scale", "https://nottoscale.tv"),
    ("Nexus Interactive", "https://www.unit9.com"),
    ("Active Motion", "https://www.jam3.com"),
    ("Media.Monks", "https://www.mediamonks.com"),
    ("Tool of NA", "https://www.toolofna.com"),
    ("1stAveMachine", "https://www.1stavemachine.com"),
    ("Caviar Studio", "https://www.caviar.tv"),
    ("Smuggler", "https://www.smugglersite.com"),
    ("Reset Content", "https://www.resetcontent.com"),
    ("Biscuit Filmworks", "https://www.biscuitfilmworks.com"),
    ("Prettybird", "https://www.prettybird.co"),
    ("Division Paris", "https://www.division.global"),
    ("Iconoclast", "https://www.iconoclast.tv"),
    ("Riff Raff Films", "https://www.riffrafffilms.tv"),
    ("Blink Productions", "https://www.blinkprods.com"),
    ("Somesuch", "https://www.somesuch.co"),
    ("Pulse Films", "https://www.pulsefilms.com"),
    ("Anonymous Content", "https://www.anonymouscontent.com"),
    ("MJZ", "https://www.mjz.com"),
    ("RadicalMedia", "https://www.radicalmedia.com"),
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BAD_DOM = ("sentry.io", "wixpress.com", "example.com", "schema.org", "w3.org", "googleapis.com", "facebook.com", "instagram.com", "twitter.com", "linkedin.com", "itv.com")
BAD_EXT = (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".css", ".js")


def load_env(key, default=""):
    v = os.environ.get(key, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, val = ln.split("=", 1)
                if k.strip() == key:
                    return val.strip().strip('"').strip("'")
    return default


def load_json(fp, default):
    if os.path.exists(fp):
        try:
            return json.load(open(fp, encoding="utf-8-sig"))
        except Exception:
            pass
    return default


def save_json(fp, obj):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)


def step1_self_heal_products_and_gateways():
    print("=" * 78)
    print(" [1/4] SELF-HEALING ALL 118 PRODUCTS, PRICE_CENTS, PORT 8010, RENDER & PRINTIFY")
    print("=" * 78)
    res = {"skus": 0, "healed": 0, "local_8010": False, "render_catalog_200": False, "render_previews": 0, "printify_6_of_6": False}

    # A. Lock exact price_cents & descriptions on Codex + Luxury flagship SKUs
    price_locks = {
        "cdx-001": (2800, 28),
        "cdx-002": (2900, 29),
        "cdx-003": (3100, 31),
        "cdx-004": (3400, 34),
        "cdx-005": (3900, 39),
        "cdx-006": (4700, 47),
        "bespoke_4k_cinema_suite": (250000, 2500),
        "sovereign_enterprise_retainer": (500000, 5000),
    }
    desc_locks = {
        "bespoke_4k_cinema_suite": (
            "Bespoke 4K Cinema 4D VFX Master Suite",
            "FLAGSHIP 4K",
            "6 bespoke 3840x2160 4K BT.709 volumetric loops rendered in your custom brand hex colors + 48kHz -14 LUFS harmonic stems + exclusive commercial rights.",
        ),
        "sovereign_enterprise_retainer": (
            "Sovereign Enterprise Autonomous Visual Pipeline",
            "WHITE-GLOVE",
            "White-glove custom 4K volumetric content engine, full commercial studio licensing, and automated multi-channel monetization deployment.",
        ),
    }

    if os.path.exists(PUB_CAT):
        cat = load_json(PUB_CAT, {})
        streams = cat.get("streams") or []
        res["skus"] = len(streams)
        changed = False
        for s in streams:
            sk = str(s.get("sku") or "").lower()
            if sk in price_locks:
                pc, pu = price_locks[sk]
                if s.get("price_cents") != pc or s.get("price_usd") != pu:
                    s["price_cents"] = pc
                    s["price_usd"] = pu
                    s["price"] = pu
                    s["one_time_usd"] = pu
                    res["healed"] += 1
                    changed = True
            if sk in desc_locks:
                nm, bdg, dsc = desc_locks[sk]
                if s.get("desc") != dsc or s.get("badge") != bdg or s.get("name") != nm:
                    s["name"] = nm
                    s["badge"] = bdg
                    s["desc"] = dsc
                    res["healed"] += 1
                    changed = True
            # Ensure every SKU has valid integer price_cents > 0
            if not s.get("price_cents") and (s.get("price_usd") or s.get("price")):
                s["price_cents"] = int(round(float(s.get("price_usd") or s.get("price")) * 100))
                res["healed"] += 1
                changed = True
        if changed:
            cat["total_skus"] = len(streams)
            save_json(PUB_CAT, cat)
            os.makedirs(os.path.dirname(MAS_CAT), exist_ok=True)
            shutil.copy2(PUB_CAT, MAS_CAT)

    # B. Local Port 8010 auto-heal
    try:
        res["local_8010"] = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=5).status_code == 200
    except Exception:
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(pyw):
            pyw = sys.executable
        launcher = os.path.join(ROOT, "modules", "run_local_8010.py")
        if os.path.exists(launcher):
            subprocess.Popen([pyw, launcher], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            time.sleep(3)
            try:
                res["local_8010"] = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=5).status_code == 200
            except Exception:
                pass

    # C. Live Render /catalog + 8/8 /previews/ verification
    try:
        res["render_catalog_200"] = requests.get(BASE_CAT, timeout=20).status_code == 200
    except Exception:
        pass
    for im in ("CDX-001.jpg", "CDX-002.jpg", "CDX-003.jpg", "CDX-004.jpg", "CDX-005.jpg", "CDX-006.jpg", "vault_ep06.jpg", "vault_ep07.jpg"):
        try:
            if requests.head(f"https://sovereigncore-gateway.onrender.com/previews/{im}", timeout=10).status_code == 200:
                res["render_previews"] += 1
        except Exception:
            pass

    # D. Printify Shop 30053223 live Shopify connection check
    ptok = load_env("PRINTIFY_API_TOKEN")
    pshop = load_env("PRINTIFY_SHOP_ID", "30053223")
    if ptok and pshop.isdigit():
        try:
            pr = requests.get(
                f"https://api.printify.com/v1/shops/{pshop}/products.json",
                params={"limit": 10},
                headers={"Authorization": f"Bearer {ptok}", "User-Agent": "OracleSystems-Omni/1.0"},
                timeout=15,
            )
            if pr.status_code == 200:
                items = (pr.json().get("data") if isinstance(pr.json(), dict) else []) or []
                res["printify_6_of_6"] = sum(1 for x in items if "CDX-" in str(x.get("title", "")).upper()) >= 6
        except Exception:
            pass

    print(
        f"  [STOREFRONT] SKUs={res['skus']} | HealedFields={res['healed']} | Local8010={res['local_8010']} | "
        f"Render200={res['render_catalog_200']} | Previews={res['render_previews']}/8 | Printify6/6={res['printify_6_of_6']}"
    )
    return res


def get_yt():
    if not os.path.exists(YT_TOK):
        return None
    td = load_json(YT_TOK, {})
    c = Credentials(
        token=td.get("token"),
        refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"),
        client_secret=td.get("client_secret"),
        scopes=td.get("scopes"),
    )
    if c.refresh_token:
        try:
            c.refresh(Request())
            td["token"] = c.token
            save_json(YT_TOK, td)
        except Exception as ex:
            print(f"  [YT AUTH EXPIRED] Run modules\\reauth_youtube_oauth.py ({str(ex)[:110]})")
            return None
    return build("youtube", "v3", credentials=c)


def step2_upgrade_youtube_engagement_and_sales():
    print("\n" + "=" * 78)
    print(" [2/4] YOUTUBE AUTO-UPGRADE (LIKE/FOLLOW/SUBSCRIBE/SHARE/SAVE/COMMENT + LINKS)")
    print("=" * 78)
    res = {"public_checked": 0, "descs_upgraded": 0, "playlist_added": 0, "quota_paused": False}
    yt = get_yt()
    if not yt:
        print("  [WARN] YouTube token unavailable.")
        return res

    try:
        ch = (yt.channels().list(part="id,contentDetails", mine=True).execute().get("items") or [{}])[0]
        if ch.get("id") != PRIMARY_CH:
            return res
        uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50).execute().get("items") or []
        vids = [it["contentDetails"]["videoId"] for it in pl_items if it.get("contentDetails", {}).get("videoId")]
        vlist = yt.videos().list(part="snippet,status", id=",".join(vids[:50])).execute().get("items") or [] if vids else []
    except HttpError as ex:
        print(f"  [YT QUOTA/API] {str(ex)[:130]}")
        res["quota_paused"] = True
        return res

    # Locate public Binge Loop playlist
    binge_pl = ""
    pl_vids = set()
    try:
        rpl = yt.playlists().list(part="snippet", mine=True, maxResults=25).execute()
        for it in (rpl.get("items") or []):
            if (it.get("snippet") or {}).get("title") == BINGE_PL_TITLE:
                binge_pl = it["id"]
                break
        if binge_pl:
            pitems = yt.playlistItems().list(part="contentDetails", playlistId=binge_pl, maxResults=50).execute().get("items") or []
            pl_vids = {it["contentDetails"]["videoId"] for it in pitems}
    except Exception:
        pass

    for v in vlist:
        if (v.get("status") or {}).get("privacyStatus") != "public":
            continue
        res["public_checked"] += 1
        vid = v["id"]
        snip = v.get("snippet") or {}
        title = snip.get("title") or ""
        desc = snip.get("description") or ""
        cat_id = snip.get("categoryId") or "22"
        tags = list(snip.get("tags") or [])

        # Inject full LIKE/FOLLOW/SUBSCRIBE/SHARE/SAVE/COMMENT + value ladder into every public video missing it
        if "SUPPORT THE SIGNAL: LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!" not in desc and res["descs_upgraded"] < 8:
            clean_top = desc.split("------------------------------------------------------------")[0].strip()
            new_desc = (clean_top + "\n\n" + VALUE_LADDER_BLOCK)[:4900] if clean_top else VALUE_LADDER_BLOCK[:4900]
            try:
                yt.videos().update(
                    part="snippet",
                    body={"id": vid, "snippet": {"title": title[:98], "description": new_desc, "categoryId": cat_id, "tags": list(dict.fromkeys(tags + ["4DArt", "SacredGeometry", "432Hz", "OracleSystems"]))[:14]}},
                ).execute()
                res["descs_upgraded"] += 1
                print(f"  [ENGAGEMENT+LINKS] Updated https://youtu.be/{vid} | '{title[:52]}'")
            except HttpError as ex:
                if "quotaExceeded" in str(ex):
                    res["quota_paused"] = True
                    break

        # Chain into Binge Loop Playlist
        if binge_pl and vid not in pl_vids and res["playlist_added"] < 5 and not res["quota_paused"]:
            try:
                yt.playlistItems().insert(
                    part="snippet",
                    body={"snippet": {"playlistId": binge_pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                ).execute()
                pl_vids.add(vid)
                res["playlist_added"] += 1
                print(f"  [PLAYLIST+] Chained https://youtu.be/{vid} into Binge Loop")
            except HttpError as ex:
                if "quotaExceeded" in str(ex):
                    res["quota_paused"] = True
                    break

    print(f"  [YT SUMMARY] Public={res['public_checked']} | UpgradedEngagementLinks={res['descs_upgraded']} | ChainedPlaylist={res['playlist_added']}")
    return res


def get_x_token():
    try:
        from modules.x_oauth2_client import get_valid_access_token
        return get_valid_access_token()
    except Exception:
        return (load_json(X_TOK, {}).get("access_token") or "").strip()


def step3_promote_next_product_on_x():
    print("\n" + "=" * 78)
    print(" [3/4] OMNICHANNEL X PROMOTER (ALL PRODUCTS + VIDEOS + ENGAGEMENT REMINDER)")
    print("=" * 78)
    st = load_json(PROMO_STATE, {"cursor": 0, "last_post_utc": "", "history": []})
    now = datetime.now(timezone.utc)

    # Enforce minimum 3-hour spacing between automated X promos to stay clean & avoid rate limits
    if st.get("last_post_utc") and "--force-x" not in sys.argv:
        try:
            elapsed_h = (now - datetime.fromisoformat(st["last_post_utc"])).total_seconds() / 3600.0
            if elapsed_h < 3.0:
                print(f"  [PACED] Last X promo was {elapsed_h:.1f}h ago (next in {3.0 - elapsed_h:.1f}h).")
                return {"posted": False, "slot": "PACED"}
        except Exception:
            pass

    xtok = get_x_token()
    if not xtok:
        print("  [WARN] X OAuth 2.0 token missing.")
        return {"posted": False, "slot": "NO_TOKEN"}

    idx = int(st.get("cursor", 0)) % len(PROMO_SLOTS)
    slot_key, text = PROMO_SLOTS[idx]
    try:
        r = requests.post(
            "https://api.x.com/2/tweets",
            headers={"Authorization": f"Bearer {xtok}", "Content-Type": "application/json"},
            json={"text": text[:280]},
            timeout=20,
        )
        if r.status_code in (200, 201):
            tid = (r.json().get("data") or {}).get("id", "")
            xurl = f"https://x.com/i/web/status/{tid}" if tid else ""
            st["cursor"] = (idx + 1) % len(PROMO_SLOTS)
            st["last_post_utc"] = now.isoformat()
            st.setdefault("history", []).append({"slot": slot_key, "url": xurl, "ts_utc": now.isoformat()})
            st["history"] = st["history"][-50:]
            save_json(PROMO_STATE, st)
            print(f"  [X LIVE PROMO] Slot={slot_key} -> {xurl}")
            return {"posted": True, "slot": slot_key, "url": xurl}
        print(f"  [X WARN] HTTP {r.status_code}: {r.text[:130]}")
    except Exception as ex:
        print(f"  [X ERR] {str(ex)[:120]}")
    return {"posted": False, "slot": slot_key}


def scan_site(pair):
    name, url = pair
    hdrs = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) OracleSystems-LeadCheck/1.0"}
    found = []
    for path in ("", "/contact", "/contact-us", "/about", "/inquiries"):
        try:
            r = requests.get(urljoin(url.rstrip("/") + "/", path.lstrip("/")), headers=hdrs, timeout=6)
            if r.status_code != 200:
                continue
            for m in EMAIL_RE.findall(r.text):
                low = m.lower()
                if any(low.endswith(x) for x in BAD_EXT) or any(bd in low for bd in BAD_DOM):
                    continue
                if low.startswith(("noreply", "no-reply", "+noreply", "privacy", "legal", "jobs@", "careers@", "press@", "pr@", "hr@", "recruit")):
                    continue
                if "+noreply" in low or "noreply@" in low:
                    continue
                found.append(low)
            if found:
                break
        except Exception:
            continue
    if not found:
        return (name, "")
    for pref in ("newbiz@", "hello@", "hi@", "info@", "contact@", "inquiries@", "sales@", "studio@", "business@"):
        for em in found:
            if em.startswith(pref):
                return (name, em)
    return (name, found[0])


def step4_b2b_hygiene_and_wave8_refill():
    print("\n" + "=" * 78)
    print(" [4/4] B2B HYGIENE, AUTO-CLOSER & WAVE 8 AUTONOMOUS STUDIO REFILL")
    print("=" * 78)
    now_iso = datetime.now(timezone.utc).isoformat()
    added = 0
    stages = {}

    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
            for em, st in [
                ("ally.grant@itv.com", "BOUNCED"),
                ("hello+noreply@takeagander.com", "DO_NOT_CONTACT"),
                ("rajan@kometmedia.com", "DO_NOT_CONTACT"),
                ("office@focuspocusmedia.com", "BOUNCED"),
            ]:
                if "updated_utc" in cols:
                    con.execute("UPDATE prospects SET stage=?, updated_utc=? WHERE LOWER(email)=?", (st, now_iso, em))
                else:
                    con.execute("UPDATE prospects SET stage=? WHERE LOWER(email)=?", (st, em))
            con.commit()

            queued_now = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
            if queued_now < 15:
                existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
                existing_cos = {str(r[0] or "").strip().lower() for r in con.execute("SELECT company FROM prospects").fetchall()}
                to_scan = [s for s in WAVE8_STUDIOS if s[0].lower() not in existing_cos]
                with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
                    for name, em in ex.map(scan_site, to_scan):
                        if not em or em in existing:
                            continue
                        if "updated_utc" in cols:
                            con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)", (name, em, now_iso))
                        else:
                            con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')", (name, em))
                        existing.add(em)
                        added += 1
                        print(f"  [WAVE 8 QUEUED+] {name:<24} -> {em}")
                con.commit()

            stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())

    # Run safe auto-closer for any real human replies
    closer_fp = os.path.join(ROOT, "modules", "b2b_auto_closer_443.py")
    if os.path.exists(closer_fp):
        subprocess.run([sys.executable, closer_fp, "--live"], cwd=ROOT, check=False)

    print(f"  [B2B SUMMARY] Wave8Added={added} | CRM_Stages={stages}")
    return {"wave8_added": added, "stages": stages}


def main():
    s1 = step1_self_heal_products_and_gateways()
    s2 = step2_upgrade_youtube_engagement_and_sales()
    s3 = step3_promote_next_product_on_x()
    s4 = step4_b2b_hygiene_and_wave8_refill()
    rep = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "storefront": s1,
        "youtube": s2,
        "x_promo": s3,
        "b2b": s4,
    }
    save_json(REPORT_FP, rep)
    print("\n" + "=" * 78)
    print(f" [OMNICHANNEL COMPLETE] Report={REPORT_FP}")
    print("=" * 78)


if __name__ == "__main__":
    main()
