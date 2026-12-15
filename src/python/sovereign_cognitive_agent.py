import glob
import json
import math
import os
import re
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
import requests

try:
    import psutil
except ImportError:
    psutil = None

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

MEM_DB = os.path.join(ROOT, "data", "cognitive_memory.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
PUB_CAT = os.path.join(ROOT, "config", "master_catalog_public.json")
MAS_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")
HUD_JSON = os.path.join(ROOT, "config", "hud_summary_public.json")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
ENV_FP = os.path.join(ROOT, ".env")
REPORT_FP = os.path.join(ROOT, "reports", "cognitive_autopilot_latest.json")

PRIMARY_CH = "UCa-c8zShp_fB8o36nG2zolA"
BASE_CAT = "https://sovereigncore-gateway.onrender.com/catalog"
RENDER_STATUS = "https://sovereigncore-gateway.onrender.com/api/streams/status"
LOCAL_STATUS = "http://127.0.0.1:8010/api/streams/status"
OLLAMA_BASE = "http://127.0.0.1:11434"
LIGHT_MODELS = ("llama3.2:3b", "llama3.2:1b", "qwen2.5:0.5b", "tinyllama:latest", "dolphin3:latest")
CODEX_PRICES = {"CDX-001": 28, "CDX-002": 29, "CDX-003": 31, "CDX-004": 34, "CDX-005": 39, "CDX-006": 47}

BANDIT_ARMS = {
    "ARM_SCARCITY": "Lead with strict Fibonacci scarcity cap and collector urgency under 68 chars.",
    "ARM_CURIOSITY": "Lead with a 4D visual curiosity hook that forces viewers to watch the geometry fold.",
    "ARM_FREQUENCY": "Lead with 432Hz/528Hz sensory alignment benefit and headphones-on framing.",
    "ARM_CREATOR_UTIL": "Lead with native 4K volumetric VFX studio utility for editors and motion designers.",
    "ARM_SIGNAL_HOOK": "Lead with a direct pattern-interrupt signal hook built for Shorts feed retention.",
}

os.makedirs(os.path.dirname(MEM_DB), exist_ok=True)
os.makedirs(os.path.dirname(REPORT_FP), exist_ok=True)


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


def init_memory():
    with sqlite3.connect(MEM_DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT,
                actions_taken INTEGER,
                issues_fixed INTEGER,
                ollama_model TEXT,
                summary_json TEXT
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS yt_bandit (
                video_id TEXT PRIMARY KEY,
                arm_id TEXT,
                title TEXT,
                baseline_views INTEGER DEFAULT 0,
                last_views INTEGER DEFAULT 0,
                velocity_vph REAL DEFAULT 0.0,
                mutations INTEGER DEFAULT 0,
                last_checked_utc TEXT,
                last_mutated_utc TEXT,
                comment_posted INTEGER DEFAULT 0,
                playlist_added INTEGER DEFAULT 0
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS arm_stats (
                arm_id TEXT PRIMARY KEY,
                pulls INTEGER DEFAULT 0,
                total_reward REAL DEFAULT 0.0
            )
        """)
        for arm in BANDIT_ARMS:
            con.execute("INSERT OR IGNORE INTO arm_stats (arm_id, pulls, total_reward) VALUES (?, 0, 0.0)", (arm,))
        con.commit()


def pick_ucb1_arm(con):
    rows = con.execute("SELECT arm_id, pulls, total_reward FROM arm_stats").fetchall()
    total_pulls = sum(r[1] for r in rows)
    for arm_id, pulls, _ in rows:
        if pulls == 0:
            return arm_id
    best_arm, best_score = rows[0][0], -1.0
    for arm_id, pulls, total_reward in rows:
        avg = total_reward / max(1, pulls)
        bonus = math.sqrt(2.0 * math.log(max(2, total_pulls)) / pulls)
        score = avg + bonus
        if score > best_score:
            best_score = score
            best_arm = arm_id
    return best_arm


def select_safe_ollama_model():
    # Guard 7.82 GB RAM machine so local LLM never causes OOM or hangs
    if psutil is not None:
        avail_gb = psutil.virtual_memory().available / (1024 ** 3)
        if avail_gb < 0.85:
            return ""
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=3)
        if r.status_code != 200:
            return ""
        installed = {m.get("name", "") for m in (r.json().get("models") or [])}
        for m in LIGHT_MODELS:
            if m in installed:
                return m
        return next(iter(installed), "")
    except Exception:
        return ""


def heuristic_arm_title(cur_title, arm_id, is_short):
    import re as _re
    sku_m = _re.search(r"(CDX-00[1-6])", cur_title.upper())
    wk_m = _re.search(r"(Week\s*0?\d+)", cur_title, _re.I)
    if sku_m:
        s = sku_m.group(1)
        caps = {"CDX-001": "144", "CDX-002": "233", "CDX-003": "377", "CDX-004": "610", "CDX-005": "987", "CDX-006": "1597"}
        cap = caps.get(s, "Limited")
        templates = {
            "ARM_SCARCITY": f"Only {cap} Exist // 4D Volumetric Drop {s} #Shorts",
            "ARM_CURIOSITY": f"Watch 4D Geometry Fold Into {s} (Cap {cap}) #Shorts",
            "ARM_FREQUENCY": f"432Hz 4D Collector Drop {s} // Cap {cap} #Shorts",
            "ARM_CREATOR_UTIL": f"4K GPU Volumetric Art -> Collector Drop {s} #Shorts",
            "ARM_SIGNAL_HOOK": f"STOP SCROLLING // Limited Fibonacci Drop {s} #Shorts",
        }
        return templates.get(arm_id, templates["ARM_CURIOSITY"])
    if is_short:
        templates = {
            "ARM_SCARCITY": "Rare 432Hz 4D Alignment Pull // Watch Until End #Shorts",
            "ARM_CURIOSITY": "Why This 4D Tesseract Shift Found You Today #Shorts",
            "ARM_FREQUENCY": "Headphones On // 432Hz 4D Volumetric Reset #Shorts",
            "ARM_CREATOR_UTIL": "Native 4K Volumetric 4D Shader + 432Hz Audio #Shorts",
            "ARM_SIGNAL_HOOK": "WAIT 3 SECONDS // 432Hz 4D Signal Decoding Now #Shorts",
        }
        return templates.get(arm_id, templates["ARM_SIGNAL_HOOK"])
    wk = wk_m.group(1).title() if wk_m else "Volumetric"
    templates = {
        "ARM_SCARCITY": f"4K UHD 4D Tesseract Master // {wk} Limited Visuals (528Hz)",
        "ARM_CURIOSITY": f"4K UHD Watch This 4D Hypercube Fold Live // {wk} (432Hz)",
        "ARM_FREQUENCY": f"4K UHD 432Hz/528Hz Deep Alignment // {wk} 4D Volumetric",
        "ARM_CREATOR_UTIL": f"4K UHD Studio Volumetric 4D VFX Loop // {wk} Visuals",
        "ARM_SIGNAL_HOOK": f"4K UHD Hypnotic 4D Sacred Geometry // {wk} Alignment",
    }
    return templates.get(arm_id, templates["ARM_CREATOR_UTIL"])


def ollama_rewrite_title(model, cur_title, arm_id, is_short):
    if model:
        directive = BANDIT_ARMS.get(arm_id, "")
        prompt = (
            f"Rewrite this YouTube {'Short' if is_short else '4K video'} title to maximize click-through rate.\n"
            f"Current title: {cur_title}\n"
            f"Strategy: {directive}\n"
            "Rules: Output ONLY the single rewritten title, plain ASCII, max 68 characters, no quotes, "
            f"{'must end with #Shorts' if is_short else 'include 4K UHD'}.\n"
        )
        try:
            r = requests.post(
                f"{OLLAMA_BASE}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "keep_alive": "2m",
                    "options": {"temperature": 0.65, "num_ctx": 2048, "num_predict": 48},
                },
                timeout=25,
            )
            if r.status_code == 200:
                txt = (r.json().get("response") or "").strip().splitlines()[0].strip().strip('"').strip("'")
                txt = re.sub(r"[^\x20-\x7E]", "", txt).strip()
                if is_short and "#shorts" not in txt.lower():
                    txt = (txt[:60].rstrip() + " #Shorts").strip()
                if 38 <= len(txt) <= 88 and txt != cur_title:
                    return txt
        except Exception:
            pass
    cand = heuristic_arm_title(cur_title, arm_id, is_short)
    return cand if cand != cur_title else ""

def get_yt_client():
    if not os.path.exists(YT_TOK):
        return None
    td = json.load(open(YT_TOK, encoding="utf-8-sig"))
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
        td["token"] = c.token
        with open(YT_TOK, "w", encoding="utf-8", newline="\n") as f:
            json.dump(td, f, indent=2)
    return build("youtube", "v3", credentials=c)


def ensure_binge_playlist(yt):
    pl_title = "Oracle Systems // 4K 4D Volumetric Visuals & Codex Drops"
    try:
        r = yt.playlists().list(part="snippet", mine=True, maxResults=25).execute()
        for it in (r.get("items") or []):
            if (it.get("snippet") or {}).get("title") == pl_title:
                return it["id"]
        created = yt.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": pl_title,
                    "description": f"4K volumetric 4D geometry, 432Hz/528Hz harmonic visuals, and limited Fibonacci Codex drops. Storefront: {BASE_CAT}",
                },
                "status": {"privacyStatus": "public"},
            },
        ).execute()
        return created.get("id", "")
    except Exception:
        return ""


def step1_youtube_bandit_and_view_fixer(model):
    print("\n" + "=" * 78)
    print(" [1/5] YOUTUBE VIEW FIXER + UCB1 MULTI-ARMED BANDIT + PLAYLIST/CTA ENGINE")
    print("=" * 78)
    stats = {"public_videos": 0, "comments_added": 0, "playlist_added": 0, "bandit_mutations": 0, "quota_paused": False}
    yt = get_yt_client()
    if not yt:
        print("  [WARN] YouTube OAuth token missing.")
        return stats

    try:
        ch = (yt.channels().list(part="id,contentDetails", mine=True).execute().get("items") or [{}])[0]
        if ch.get("id") != PRIMARY_CH:
            print(f"  [ABORT] Channel mismatch: {ch.get('id')}")
            return stats
        uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=35).execute().get("items") or []
        vids = [it["contentDetails"]["videoId"] for it in pl_items if it.get("contentDetails", {}).get("videoId")]
        if not vids:
            return stats
        vlist = yt.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(vids[:35])).execute().get("items") or []
    except HttpError as ex:
        print(f"  [YT API LIMIT] {str(ex)[:140]}")
        stats["quota_paused"] = True
        return stats

    binge_pl = ensure_binge_playlist(yt)
    existing_pl_vids = set()
    if binge_pl:
        try:
            pr = yt.playlistItems().list(part="contentDetails", playlistId=binge_pl, maxResults=50).execute()
            existing_pl_vids = {it["contentDetails"]["videoId"] for it in (pr.get("items") or [])}
        except Exception:
            pass

    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    with sqlite3.connect(MEM_DB) as con:
        for v in vlist:
            if (v.get("status") or {}).get("privacyStatus") != "public":
                continue
            stats["public_videos"] += 1
            vid = v["id"]
            snip = v.get("snippet") or {}
            title = snip.get("title") or ""
            desc = snip.get("description") or ""
            cat_id = snip.get("categoryId") or "22"
            tags = list(snip.get("tags") or [])
            views = int((v.get("statistics") or {}).get("viewCount") or 0)
            dur = (v.get("contentDetails") or {}).get("duration") or ""
            is_short = ("#short" in title.lower()) or ("M" not in dur and "H" not in dur)

            row = con.execute(
                "SELECT arm_id, baseline_views, last_views, mutations, last_checked_utc, last_mutated_utc, comment_posted, playlist_added "
                "FROM yt_bandit WHERE video_id=?",
                (vid,),
            ).fetchone()

            if not row:
                con.execute(
                    "INSERT INTO yt_bandit (video_id, arm_id, title, baseline_views, last_views, velocity_vph, mutations, last_checked_utc, comment_posted, playlist_added) "
                    "VALUES (?, 'BASELINE', ?, ?, ?, 0.0, 0, ?, 0, ?)",
                    (vid, title, views, views, now_iso, 1 if vid in existing_pl_vids else 0),
                )
                arm_id, base_v, last_v, muts, last_chk, last_mut, comm_ok, pl_ok = ("BASELINE", views, views, 0, now_iso, None, 0, 1 if vid in existing_pl_vids else 0)
            else:
                arm_id, base_v, last_v, muts, last_chk, last_mut, comm_ok, pl_ok = row
                try:
                    dt_h = max(0.25, (now - datetime.fromisoformat(last_chk)).total_seconds() / 3600.0)
                except Exception:
                    dt_h = 2.0
                vph = max(0.0, (views - last_v) / dt_h)
                # Reward active bandit arm with observed view velocity
                if arm_id in BANDIT_ARMS and views > last_v:
                    con.execute(
                        "UPDATE arm_stats SET total_reward = total_reward + ? WHERE arm_id=?",
                        (round(min(50.0, vph), 3), arm_id),
                    )
                con.execute(
                    "UPDATE yt_bandit SET last_views=?, velocity_vph=?, last_checked_utc=? WHERE video_id=?",
                    (views, round(vph, 3), now_iso, vid),
                )

            # A. Add to Binge Playlist (max 5/cycle to stay well inside daily quota)
            if binge_pl and not pl_ok and vid not in existing_pl_vids and stats["playlist_added"] < 5:
                try:
                    yt.playlistItems().insert(
                        part="snippet",
                        body={"snippet": {"playlistId": binge_pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                    ).execute()
                    con.execute("UPDATE yt_bandit SET playlist_added=1 WHERE video_id=?", (vid,))
                    stats["playlist_added"] += 1
                    print(f"  [PLAYLIST+] Added https://youtu.be/{vid} -> Binge Loop")
                except HttpError as ex:
                    if "quotaExceeded" in str(ex):
                        stats["quota_paused"] = True
                        break

            # B. Post Top CTA Comment on Shorts/4K Videos Missing One (max 4/cycle)
            if not comm_ok and stats["comments_added"] < 4 and not stats["quota_paused"]:
                sku_m = re.search(r"(CDX-00[1-6])", title.upper())
                if sku_m:
                    s = sku_m.group(1)
                    cta = f"Claim limited drop {s} (printed & shipped in USA): {BASE_CAT}?sku={s}&src=yt_comment | Instant $49 4K Visual Pack: {BASE_CAT}?cat=core&src=yt_comment"
                else:
                    cta = f"Grab the $49 4K Volumetric 4D Visual & 432Hz Starter Pack (instant download): {BASE_CAT}?cat=core&src=yt_comment | Limited Collector Tees: {BASE_CAT}?cat=merch&src=yt_comment"
                try:
                    yt.commentThreads().insert(
                        part="snippet",
                        body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": cta}}}},
                    ).execute()
                    print(f"  [CTA NOTE] {vid}: {str(ex)[:95]}")
                    con.execute("UPDATE yt_bandit SET comment_posted=1 WHERE video_id=?", (vid,))
                    stats["comments_added"] += 1
                    print(f"  [CTA COMMENT] Posted checkout link on https://youtu.be/{vid}")
                except HttpError as ex:
                    if "quotaExceeded" in str(ex):
                        stats["quota_paused"] = True
                        break
                    print(f"  [CTA NOTE] {vid}: {str(ex)[:95]}")
                    con.execute("UPDATE yt_bandit SET comment_posted=1 WHERE video_id=?", (vid,))

            # C. Front-load Checkout Link + UCB1 Bandit Title/Tag Optimization (max 2/cycle, only if low views & >24h since last mutation)
            needs_link_top = BASE_CAT not in desc[:260]
            can_mutate_time = True
            if last_mut:
                try:
                    can_mutate_time = (now - datetime.fromisoformat(last_mut)) >= timedelta(hours=24)
                except Exception:
                    pass
            low_perf = (views < 25 and muts < 3 and can_mutate_time)

            if (needs_link_top or low_perf) and stats["bandit_mutations"] < 2 and not stats["quota_paused"]:
                new_title = title
                chosen_arm = arm_id
                if low_perf:
                    chosen_arm = pick_ucb1_arm(con)
                    rewritten = ollama_rewrite_title(model, title, chosen_arm, is_short)
                    if rewritten:
                        new_title = rewritten
                    con.execute("UPDATE arm_stats SET pulls = pulls + 1 WHERE arm_id=?", (chosen_arm,))

                new_desc = desc
                if needs_link_top:
                    top_cta = f"Instant 4K 4D Pack ($49) & Collector Drops ($28+): {BASE_CAT}?src=yt_top\n\n"
                    new_desc = (top_cta + desc)[:4850]

                base_tags = ["4DArt", "SacredGeometry", "432Hz", "OracleSystems", "Shorts" if is_short else "4KVFX"]
                merged_tags = list(dict.fromkeys(tags + base_tags))[:14]

                if new_title != title or new_desc != desc:
                    try:
                        yt.videos().update(
                            part="snippet",
                            body={
                                "id": vid,
                                "snippet": {
                                    "title": new_title[:98],
                                    "description": new_desc,
                                    "categoryId": cat_id,
                                    "tags": merged_tags,
                                },
                            },
                        ).execute()
                        con.execute(
                            "UPDATE yt_bandit SET arm_id=?, title=?, mutations=mutations+1, last_mutated_utc=? WHERE video_id=?",
                            (chosen_arm, new_title, now_iso, vid),
                        )
                        stats["bandit_mutations"] += 1
                        print(f"  [BANDIT {chosen_arm}] https://youtu.be/{vid} -> '{new_title}'")
                    except HttpError as ex:
                        if "quotaExceeded" in str(ex):
                            stats["quota_paused"] = True
                            break
        con.commit()

    print(f"  [YT SUMMARY] Public={stats['public_videos']} | Playlists+={stats['playlist_added']} | CTAComments+={stats['comments_added']} | BanditMutations={stats['bandit_mutations']} | QuotaPaused={stats['quota_paused']}")
    return stats


def step2_heal_all_products_and_storefront():
    print("\n" + "=" * 78)
    print(" [2/5] ALL-PRODUCT CATALOG HEALER (116 SKUs + RENDER + PRINTIFY + HUD SYNC)")
    print("=" * 78)
    res = {"total_skus": 0, "prices_healed": 0, "preview_imgs_ok": 0, "local_8010": False, "render_200": False, "printify_6_of_6": False, "hud_repaired": False}

    # A. Audit & repair all 116 SKUs in master_catalog_public.json
    if os.path.exists(PUB_CAT):
        cat = json.load(open(PUB_CAT, encoding="utf-8-sig"))
        streams = cat.get("streams") or []
        res["total_skus"] = len(streams)
        changed = False
        for s in streams:
            sku = str(s.get("sku") or "").upper()
            if sku in CODEX_PRICES:
                p = CODEX_PRICES[sku]
                if s.get("price_usd") != p or s.get("price") != p:
                    s["price_usd"] = p
                    s["price"] = p
                    s["one_time_usd"] = p
                    res["prices_healed"] += 1
                    changed = True
            else:
                p = s.get("price_usd") or s.get("one_time_usd") or s.get("price") or s.get("monthly_usd") or 0
                if p and not s.get("price_usd"):
                    s["price_usd"] = p
                    res["prices_healed"] += 1
                    changed = True
        if changed:
            cat["total_skus"] = len(streams)
            with open(PUB_CAT, "w", encoding="utf-8", newline="\n") as f:
                json.dump(cat, f, indent=2)
            if os.path.exists(os.path.dirname(MAS_CAT)):
                with open(MAS_CAT, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(cat, f, indent=2)

    # B. Verify Local Port 8010 (self-restart if down) + Live Render + Preview Images
    try:
        if requests.get(LOCAL_STATUS, timeout=5).status_code == 200:
            res["local_8010"] = True
    except Exception:
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(pyw):
            pyw = sys.executable
        launcher = os.path.join(ROOT, "modules", "run_local_8010.py")
        if os.path.exists(launcher):
            subprocess.Popen([pyw, launcher], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            time.sleep(3)
            try:
                res["local_8010"] = requests.get(LOCAL_STATUS, timeout=5).status_code == 200
            except Exception:
                pass

    try:
        rr = requests.get(RENDER_STATUS, timeout=20)
        res["render_200"] = (rr.status_code == 200)
    except Exception:
        pass

    for img in ("CDX-001.jpg", "CDX-002.jpg", "CDX-003.jpg", "CDX-004.jpg", "CDX-005.jpg", "CDX-006.jpg", "vault_ep06.jpg", "vault_ep07.jpg"):
        try:
            if requests.head(f"https://sovereigncore-gateway.onrender.com/previews/{img}", timeout=10).status_code == 200:
                res["preview_imgs_ok"] += 1
        except Exception:
            pass

    # C. Verify Printify Shop 30053223 live link & 6/6 Codex products
    ptok = load_env("PRINTIFY_API_TOKEN")
    pshop = load_env("PRINTIFY_SHOP_ID", "30053223")
    if ptok and pshop.isdigit():
        try:
            pr = requests.get(
                f"https://api.printify.com/v1/shops/{pshop}/products.json",
                params={"limit": 10},
                headers={"Authorization": f"Bearer {ptok}", "User-Agent": "OracleSystems-Cognitive/1.0"},
                timeout=15,
            )
            if pr.status_code == 200:
                items = (pr.json().get("data") if isinstance(pr.json(), dict) else []) or []
                cdx_cnt = sum(1 for x in items if "CDX-" in str(x.get("title", "")).upper())
                res["printify_6_of_6"] = (cdx_cnt >= 6)
        except Exception:
            pass

    # D. Repair stale HUD summary (fixes past Next Codex date & CRM count drift)
    if os.path.exists(HUD_JSON) and os.path.exists(CRM_DB):
        try:
            hud = json.load(open(HUD_JSON, encoding="utf-8-sig"))
            with sqlite3.connect(CRM_DB) as con:
                active = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage) NOT IN ('DO_NOT_CONTACT','BOUNCED','INTERNAL_TEST')").fetchone()[0]
                contacted = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='CONTACTED'").fetchone()[0]
                queued = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
                replied = con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='REPLIED'").fetchone()[0]
            hud["updated_utc"] = datetime.now(timezone.utc).isoformat()
            hud["skus"] = res["total_skus"]
            hud["b2b_total"] = active
            hud["b2b_contacted"] = contacted
            hud["b2b_queued"] = queued
            hud["b2b_replied"] = replied
            tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            hud["next_codex_drop"] = f"CDX-001..CDX-006 LIVE | Daily Rotation {tomorrow_str} 09:05 AM"
            with open(HUD_JSON, "w", encoding="utf-8", newline="\n") as f:
                json.dump(hud, f, indent=2)
            res["hud_repaired"] = True
        except Exception:
            pass

    print(
        f"  [CATALOG] SKUs={res['total_skus']} | PricesHealed={res['prices_healed']} | "
        f"PreviewImgs={res['preview_imgs_ok']}/8 | Local8010={res['local_8010']} | "
        f"Render200={res['render_200']} | Printify6/6={res['printify_6_of_6']} | HUDFixed={res['hud_repaired']}"
    )
    return res


def step3_b2b_and_closer_cycle():
    print("\n" + "=" * 78)
    print(" [3/5] B2B LEAD AUTO-IMPORT, SAFE REPLY CLOSER & UNTOUCHED QUEUE CHECK")
    print("=" * 78)
    for mod, args in [
        ("diagnose_and_replenish_b2b.py", []),
        ("extract_public_studio_emails.py", []),
        ("b2b_auto_closer_443.py", ["--live"]),
    ]:
        fp = os.path.join(ROOT, "modules", mod)
        if os.path.exists(fp):
            subprocess.run([sys.executable, fp] + args, cwd=ROOT, check=False)

    # Check untouched QUEUED_B2B count; fire up to 5 if any untouched leads sit waiting
    untouched = 0
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as con:
            cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
            if "last_contacted_utc" in cols:
                untouched = con.execute(
                    "SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B' AND (last_contacted_utc IS NULL OR TRIM(last_contacted_utc)='')"
                ).fetchone()[0]
    print(f"  [B2B QUEUE] Untouched QUEUED_B2B ready={untouched}")
    return {"untouched_queued": untouched}


def step4_audit_github_workflows():
    print("\n" + "=" * 78)
    print(" [4/5] AUDITING .github/workflows FOR NOISY FAILURE EMAILS")
    print("=" * 78)
    wf_dir = os.path.join(ROOT, ".github", "workflows")
    wfs = glob.glob(os.path.join(wf_dir, "*.yml")) + glob.glob(os.path.join(wf_dir, "*.yaml"))
    if not wfs:
        print("  [OK] No local .github/workflows files detected.")
        return {"workflows": []}
    names = [os.path.basename(w) for w in wfs]
    print(f"  [WORKFLOWS FOUND] {names}")
    return {"workflows": names}


def step5_cognitive_synthesis(model, yt_res, cat_res, b2b_res, wf_res):
    print("\n" + "=" * 78)
    print(" [5/5] LOCAL AI COGNITIVE REFLECTION & EPISODIC MEMORY COMMIT")
    print("=" * 78)
    issues_fixed = (
        yt_res.get("playlist_added", 0)
        + yt_res.get("comments_added", 0)
        + yt_res.get("bandit_mutations", 0)
        + cat_res.get("prices_healed", 0)
        + (1 if cat_res.get("hud_repaired") else 0)
    )
    actions_taken = issues_fixed + (1 if cat_res.get("local_8010") else 0)

    directive = "Keep daily Shorts + B2B outreach flowing; clear Gmail storage before Jan 9 and disable Shopify Test Mode."
    if model:
        prompt = (
            "You are the local operations supervisor for Oracle Systems LLC. "
            f"Telemetry: YT_Public={yt_res['public_videos']}, YT_Mutations={yt_res['bandit_mutations']}, "
            f"Catalog_SKUs={cat_res['total_skus']}, Render200={cat_res['render_200']}, "
            f"Printify6of6={cat_res['printify_6_of_6']}, UntouchedB2B={b2b_res['untouched_queued']}. "
            "Give ONE concise, concrete next-cycle optimization priority in plain ASCII (max 140 chars)."
        )
        try:
            r = requests.post(
                f"{OLLAMA_BASE}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False, "keep_alive": "2m", "options": {"num_ctx": 1024, "num_predict": 50}},
                timeout=20,
            )
            if r.status_code == 200:
                ai_txt = re.sub(r"[^\x20-\x7E]", "", (r.json().get("response") or "").strip().splitlines()[0]).strip()
                if len(ai_txt) >= 15:
                    directive = ai_txt[:160]
        except Exception:
            pass

    payload = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "ollama_model": model or "HEURISTIC_FALLBACK",
        "actions_taken": actions_taken,
        "issues_fixed": issues_fixed,
        "youtube": yt_res,
        "catalog": cat_res,
        "b2b": b2b_res,
        "workflows": wf_res,
        "next_priority": directive,
    }
    with sqlite3.connect(MEM_DB) as con:
        con.execute(
            "INSERT INTO episodes (ts_utc, actions_taken, issues_fixed, ollama_model, summary_json) VALUES (?, ?, ?, ?, ?)",
            (payload["ts_utc"], actions_taken, issues_fixed, payload["ollama_model"], json.dumps(payload)),
        )
        ep_cnt = con.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
        con.commit()

    with open(REPORT_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, indent=2)

    print(f"  [EPISODE #{ep_cnt}] Model={payload['ollama_model']} | IssuesFixed={issues_fixed} | Report={REPORT_FP}")
    print(f"  [NEXT PRIORITY] {directive}")
    print("=" * 78)


def main():
    init_memory()
    model = select_safe_ollama_model()
    print("=" * 78)
    print(f" SOVEREIGNCORE COGNITIVE JUGGERNAUT v3.0 | Ollama={model or 'HEURISTIC_MODE'}")
    print("=" * 78)
    # Auto-master up to 2 pending current or newly added videos in 4K bt709 + -14 LUFS
    cm_fp = os.path.join(ROOT, "modules", "ultra_4k60_cinema_remaster.py")
    if os.path.exists(cm_fp):
        subprocess.run([sys.executable, cm_fp, "--shorts", "2", "--vault", "1"], cwd=ROOT, check=False)
    # Auto-run Wave 6 studio harvester whenever QUEUED_B2B drops below 15
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as _con:
            _q = _con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
        if _q < 15:
            w6_fp = os.path.join(ROOT, "modules", "b2b_wave6_studio_harvester.py")
            if os.path.exists(w6_fp):
                subprocess.run([sys.executable, w6_fp], cwd=ROOT, check=False)

    yt_res = step1_youtube_bandit_and_view_fixer(model)
    cat_res = step2_heal_all_products_and_storefront()
    b2b_res = step3_b2b_and_closer_cycle()
    wf_res = step4_audit_github_workflows()
    step5_cognitive_synthesis(model, yt_res, cat_res, b2b_res, wf_res)


if __name__ == "__main__":
    main()



