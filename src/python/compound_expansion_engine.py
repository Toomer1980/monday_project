import json
import os
import py_compile
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSIM_DIR = os.path.join(ROOT, "modules", "assimilated_core")
VENDOR_BAK = os.path.join(ROOT, "backups", "vendored_libs")
MASTER_CAT = os.path.join(ROOT, "data", "master_corporate_catalog.json")
CAP_INDEX = os.path.join(ROOT, "data", "assimilated_capability_index.json")
PROG_JSON = os.path.join(ROOT, "data", "sovereign_mission_progress.json")
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"
MEM_DB = os.path.join(ROOT, "data", "monday_entity_memory.db")
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

VENDORED_SHIMS = {
    "six.py", "typing_extensions.py", "docopt.py", "isympy.py",
    "pynvml.py", "pythoncom.py", "pywin32_postinstall.py",
    "pywin32_testall.py", "google_auth_httplib2.py",
}


def read_json(p, default=None):
    if not os.path.exists(p):
        return default
    try:
        return json.load(open(p, encoding="utf-8-sig", errors="replace"))
    except Exception:
        return default


def clean_and_index_assimilated():
    os.makedirs(VENDOR_BAK, exist_ok=True)
    moved = []
    domains = {"ai_agents": [], "crypto_quant": [], "revenue_crm": [], "infra_ops": [], "voice_hud": []}
    if os.path.isdir(ASSIM_DIR):
        for fn in sorted(os.listdir(ASSIM_DIR)):
            if not fn.endswith(".py") or fn == "__init__.py":
                continue
            fp = os.path.join(ASSIM_DIR, fn)
            low = fn.lower()
            if low in VENDORED_SHIMS:
                shutil.move(fp, os.path.join(VENDOR_BAK, fn))
                moved.append(fn)
                continue
            if any(k in low for k in ("arb", "btc", "crypto", "exchange", "alpha", "wallet", "mempool", "ticker", "backtest", "profit", "rebal")):
                domains["crypto_quant"].append(fn)
            elif any(k in low for k in ("stripe", "revenue", "outreach", "lead", "pricing", "financial", "ledger", "corporate")):
                domains["revenue_crm"].append(fn)
            elif any(k in low for k in ("voice", "hud", "dashboard", "speech", "mic", "transcribe", "sound")):
                domains["voice_hud"].append(fn)
            elif any(k in low for k in ("monday", "agent", "ollama", "gemini", "cognitive", "reason", "memory", "quantum", "prophet", "nexus", "omni")):
                domains["ai_agents"].append(fn)
            else:
                domains["infra_ops"].append(fn)

    idx = {
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "vendored_shims_isolated": moved,
        "active_assimilated_count": sum(len(v) for v in domains.values()),
        "domain_counts": {k: len(v) for k, v in domains.items()},
        "domains": domains,
    }
    json.dump(idx, open(CAP_INDEX, "w", encoding="utf-8", newline="\n"), indent=2)
    return idx


def build_unified_115_catalog():
    by_sku = {}

    def add_item(sku, name, cat, cents, mode="payment", interval=None, badge="ORACLE LIVE", desc=""):
        if not sku or sku in by_sku:
            return
        by_sku[sku] = {
            "sku": sku,
            "name": name,
            "category": cat,
            "price_cents": max(50, int(round(cents))),
            "mode": mode,
            "interval": interval if mode == "subscription" else None,
            "badge": badge,
            "desc": desc or f"{name} — fulfilled by Oracle Systems LLC.",
            "tax_code": "txcd_10000000",
        }

    # 1. Core 6 Sovereign Tiers
    core_defaults = [
        ("fullstorefront", "Turnkey Creator Stack (4D/5D Pipeline)", "Core Stack", 150000, "payment", None, "FLAGSHIP CREATOR", "Complete automated 4D/5D polytope & Mobius rendering + storefront stack."),
        ("pro_node", "Enterprise Pro_Node Dedicated AI Hardware", "Enterprise", 4999900, "payment", None, "ENTERPRISE HARDWARE", "Dedicated private Pro_Node hardware & SovereignCore enterprise deployment."),
        ("auravideo49", "Custom 4D Personalized Aura Transmission", "Digital Media", 4900, "payment", None, "HIGH-MARGIN 4D", "Personalized 4D holographic transmission rendered on demand."),
        ("vaultsub15", "Sovereign 4D Vault Monthly Access", "Subscription", 1500, "subscription", "month", "MRR // VAULT", "Monthly unlimited access to 30-min 4D transmissions and 432Hz audio."),
        ("assetpack15", "4D Sovereign Visual Asset Starter Pack", "Digital Assets", 1500, "payment", None, "IMPULSE PACK", "Instant download 4D motion visuals and audio assets."),
        ("tier29", "Oracle Systems Starter Automation Blueprint", "Digital Guide", 2900, "payment", None, "STARTER BLUEPRINT", "Step-by-step local AI & Stripe fulfillment blueprint."),
    ]
    for row in core_defaults:
        add_item(*row)

    # 2. 10-Stream & 100-Stream JSON Catalogs
    for rel in ("data/revenue_streams_10_catalog.json", "data/revenue_streams_100_catalog.json"):
        obj = read_json(os.path.join(ROOT, rel), {}) or {}
        for s in (obj.get("streams") or []):
            cents = s.get("price_cents")
            if cents is None and s.get("price_usd") is not None:
                cents = int(round(float(s["price_usd"]) * 100))
            add_item(
                s.get("sku"),
                s.get("name") or s.get("sku"),
                s.get("category") or "SaaS / B2B",
                cents or 9900,
                s.get("mode") or ("subscription" if s.get("interval") else "payment"),
                s.get("interval"),
                s.get("badge") or "ORACLE STREAM",
                s.get("desc") or s.get("description") or "",
            )

    # 3. 9 Deduplicated Merch SKUs from code
    for rel in ("modules/merch_store_engine.py", "modules/omega_visual_and_merch_rollout.py"):
        fp = os.path.join(ROOT, rel)
        if not os.path.exists(fp):
            continue
        txt = open(fp, encoding="utf-8-sig", errors="replace").read()
        for blk in re.findall(r'\{[^{}]*?"sku"\s*:\s*"[^"]+"[^{}]*?\}', txt):
            sku_m = re.search(r'"sku"\s*:\s*"([^"]+)"', blk)
            name_m = re.search(r'"name"\s*:\s*"([^"]+)"', blk)
            price_m = re.search(r'"(?:price_usd|retail_usd)"\s*:\s*([0-9.]+)', blk)
            if sku_m and price_m:
                add_item(
                    sku_m.group(1),
                    name_m.group(1) if name_m else sku_m.group(1),
                    "Merchandise",
                    int(round(float(price_m.group(1)) * 100)),
                    "payment",
                    None,
                    "ORACLE MERCH",
                    f"Official Oracle Systems LLC Collector Edition ({sku_m.group(1)}).",
                )

    unified = {
        "org": "Oracle Systems LLC",
        "version": "4.1-unified",
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "total_skus": len(by_sku),
        "streams": list(by_sku.values()),
    }
    json.dump(unified, open(MASTER_CAT, "w", encoding="utf-8", newline="\n"), indent=2)
    return unified


def wire_hub_to_master_catalog():
    hub_p = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
    if not os.path.exists(hub_p):
        return "missing"
    src = open(hub_p, encoding="utf-8-sig").read()
    new_src = src.replace('"revenue_streams_10_catalog.json"', '"master_corporate_catalog.json"')
    if new_src != src:
        open(hub_p, "w", encoding="utf-8", newline="\n").write(new_src)
        py_compile.compile(hub_p, doraise=True)
        return "upgraded_to_master_catalog"
    return "already_wired"


def repair_content_vault():
    vdir = os.path.join(ROOT, "Content_Vault_52Weeks")
    tdir = os.path.join(vdir, "thumbnails")
    cdir = os.path.join(ROOT, "backups", "corrupt_media")
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(cdir, exist_ok=True)
    valid, quarantined_corrupt, thumbs = [], [], []
    if os.path.isdir(vdir):
        for fn in sorted(os.listdir(vdir)):
            if not fn.lower().endswith(".mp4"):
                continue
            fp = os.path.join(vdir, fn)
            mb = round(os.path.getsize(fp) / (1024 * 1024), 2)
            if mb < 0.5:
                shutil.move(fp, os.path.join(cdir, fn))
                quarantined_corrupt.append(fn)
            else:
                valid.append({"file": fn, "mb": mb})

    try:
        from PIL import Image, ImageDraw
        for item in valid:
            stem = os.path.splitext(item["file"])[0]
            out_png = os.path.join(tdir, f"{stem}_THUMB.png")
            if not os.path.exists(out_png):
                img = Image.new("RGB", (1280, 720), (3, 9, 22))
                d = ImageDraw.Draw(img)
                for r in range(70, 420, 45):
                    d.ellipse((640 - r, 360 - r, 640 + r, 360 + r), outline=(14, 116, 144), width=2)
                d.rectangle((420, 140, 860, 560), outline=(56, 189, 248), width=4)
                d.rectangle((495, 215, 785, 485), outline=(52, 211, 153), width=3)
                for a, b in (((420, 140), (495, 215)), ((860, 140), (785, 215)), ((420, 560), (495, 485)), ((860, 560), (785, 485))):
                    d.line([a, b], fill=(125, 211, 252), width=3)
                d.rectangle((60, 585, 1220, 675), fill=(7, 25, 45), outline=(52, 211, 153), width=3)
                d.text((95, 618), f"ORACLE SYSTEMS 4D/5D // {stem.replace('_', ' ').upper()}", fill=(226, 241, 255))
                img.save(out_png, "PNG")
            thumbs.append(os.path.basename(out_png))
    except Exception:
        pass
    return {"valid_mp4s": len(valid), "quarantined_0mb": quarantined_corrupt, "thumbnails_ready": len(thumbs)}


def wake_render():
    for path in ("/api/streams/status", "/catalog"):
        url = RENDER_BASE + path
        try:
            r = requests.get(url, timeout=60.0)
            if r.status_code == 200:
                return {"online": True, "url": url, "http": 200}
        except Exception as ex:
            err = f"{type(ex).__name__}: {str(ex)[:90]}"
    return {"online": False, "url": RENDER_BASE + "/catalog", "error": err}


def check_live_youtube_channel():
    tok_p = os.path.join(ROOT, "config", "youtube_token.json")
    if not os.path.exists(tok_p):
        return {"ok": False, "reason": "no_token"}
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        td = json.load(open(tok_p, encoding="utf-8-sig"))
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
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "snippet,statistics", "mine": "true"},
            headers={"Authorization": f"Bearer {creds.token}"},
            timeout=15,
        )
        if r.status_code != 200:
            return {"ok": False, "http": r.status_code, "detail": r.text[:160]}
        items = r.json().get("items") or []
        if not items:
            return {"ok": False, "reason": "no_channel_on_token"}
        ch = items[0]
        cid = ch.get("id")
        return {
            "ok": True,
            "channel_id": cid,
            "title": (ch.get("snippet") or {}).get("title"),
            "matches_primary": cid == "UCa-c8zShp_fB8o36nG2zolA",
            "video_count": (ch.get("statistics") or {}).get("videoCount"),
        }
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:150]}


def sync_monday_sqlite(summary_text):
    if not os.path.exists(MEM_DB):
        return
    now_utc = datetime.now(timezone.utc).isoformat()
    try:
        with sqlite3.connect(MEM_DB) as con:
            con.execute("CREATE TABLE IF NOT EXISTS user_profile (field TEXT PRIMARY KEY, value TEXT NOT NULL, updated_utc TEXT NOT NULL)")
            con.execute(
                "INSERT INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?) "
                "ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc",
                ("compound_mission_status", summary_text[:400], now_utc),
            )
    except Exception:
        pass


def main():
    keepalive_only = "--keepalive" in sys.argv
    if keepalive_only:
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "monday_watchdog.py"), "--once"], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=25)
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "monday_sovereign_ops.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=45)
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "stripe_order_fulfiller_443.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=35)
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "quant_strategy_backtester.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=20)
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "b2b_funnel_analytics.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=20)
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "executive_hud_snapshot.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=35)
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "quant_arb_paper_sim.py")], cwd=ROOT, creationflags=CREATE_NO_WINDOW, timeout=30)
        wake_render()
        return

    cap = clean_and_index_assimilated()
    cat = build_unified_115_catalog()
    hub_wire = wire_hub_to_master_catalog()
    vault = repair_content_vault()
    render = wake_render()
    yt = check_live_youtube_channel()

    result = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "assimilated_clean_modules": cap["active_assimilated_count"],
        "vendored_shims_isolated": len(cap["vendored_shims_isolated"]),
        "domain_counts": cap["domain_counts"],
        "unified_master_skus": cat["total_skus"],
        "hub_catalog_upgrade": hub_wire,
        "content_vault": vault,
        "render_gateway": render,
        "youtube_live_channel": yt,
    }
    json.dump(result, open(PROG_JSON, "w", encoding="utf-8", newline="\n"), indent=2)
    sync_monday_sqlite(
        f"{cap['active_assimilated_count']} assimilated modules, {cat['total_skus']} live SKUs on port 8010, "
        f"Render={'ONLINE' if render['online'] else 'SLEEPING'}, Vault={vault['valid_mp4s']} MP4s / {vault['thumbnails_ready']} thumbs."
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()