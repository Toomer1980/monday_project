import json
import os
import py_compile
import re
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALAI_ROOT = r"C:\Users\toome\LocalAI_Core"
ASSIM_DIR = os.path.join(ROOT, "modules", "assimilated_core")
QUARANTINE_DIR = os.path.join(ROOT, "backups", "quarantined_duplicates")
MASTER_CATALOG_PATH = os.path.join(ROOT, "data", "master_corporate_catalog.json")
MANIFEST_PATH = os.path.join(ROOT, "data", "oracle_assimilated_manifest.json")
REPORT_PATH = os.path.join(ROOT, "reports", "ORACLE_ASSIMILATION_REPORT.md")
MEM_DB = os.path.join(ROOT, "data", "monday_entity_memory.db")
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
RENDER_URL = "https://sovereigncore-gateway.onrender.com/catalog"

SKIP_DIRS = {".git", "__pycache__", "venv", ".venv", "node_modules", "backups", "deliverables", "vault", "assimilated_core"}
QUARANTINE_NAMES = {"sovereign_revenue_engine.py", "sovereign_production_daemon.py", "voice_core.py"}
SECRET_KEY_PAT = re.compile(r'(["\'])(?:sk_live_|rk_live_|sk_test_)[A-Za-z0-9]{16,}\1')
SIM_FLAG_PAT = re.compile(
    r"^(\s*)(SIMULATION_MODE|SIMULATION|SIMULATED|DRY_RUN|MOCK_MODE|USE_MOCK|TEST_MODE|PAPER_TRADING)\s*=\s*True\b",
    re.MULTILINE,
)


def read_json_safe(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        return json.load(open(path, encoding="utf-8-sig", errors="replace"))
    except Exception:
        return default


def assimilate_localai_modules():
    os.makedirs(ASSIM_DIR, exist_ok=True)
    os.makedirs(QUARANTINE_DIR, exist_ok=True)
    init_py = os.path.join(ASSIM_DIR, "__init__.py")
    if not os.path.exists(init_py):
        open(init_py, "w", encoding="utf-8").write("# Assimilated LocalAI_Core modules (Oracle Systems LLC)\n")

    imported, quarantined, syntax_skipped = [], [], []
    if not os.path.exists(LOCALAI_ROOT):
        return {"source_exists": False, "imported": [], "quarantined": [], "syntax_skipped": []}

    existing_names = set()
    for dp, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if fn.endswith(".py"):
                existing_names.add(fn.lower())

    for dp, dirs, files in os.walk(LOCALAI_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in sorted(files):
            if not fn.endswith(".py"):
                continue
            src_fp = os.path.join(dp, fn)
            low = fn.lower()

            if low in QUARANTINE_NAMES:
                dst_q = os.path.join(QUARANTINE_DIR, fn)
                try:
                    shutil.copy2(src_fp, dst_q)
                    quarantined.append({"file": fn, "from": src_fp, "reason": "port_8000_or_ui_conflict"})
                except Exception:
                    pass
                continue

            if low in existing_names:
                continue

            try:
                raw = open(src_fp, encoding="utf-8-sig", errors="replace").read()
            except OSError:
                continue

            cleaned = SECRET_KEY_PAT.sub('os.environ.get("STRIPE_SECRET_KEY", "")', raw)
            cleaned = SIM_FLAG_PAT.sub(r'\1\2 = (os.environ.get("SIMULATION_MODE", "false").lower() == "true")', cleaned)
            if cleaned != raw and "import os" not in cleaned:
                cleaned = "import os\n" + cleaned

            dst_fp = os.path.join(ASSIM_DIR, fn)
            tmp_fp = dst_fp + ".tmp"
            with open(tmp_fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(cleaned)
            try:
                py_compile.compile(tmp_fp, doraise=True)
                os.replace(tmp_fp, dst_fp)
                imported.append({
                    "file": fn,
                    "source": os.path.relpath(src_fp, LOCALAI_ROOT),
                    "target": os.path.relpath(dst_fp, ROOT),
                    "sanitized": cleaned != raw,
                })
                existing_names.add(low)
            except Exception as ex:
                if os.path.exists(tmp_fp):
                    os.remove(tmp_fp)
                syntax_skipped.append({"file": fn, "error": str(ex)[:140]})

    return {
        "source_exists": True,
        "imported": imported,
        "quarantined": quarantined,
        "syntax_skipped": syntax_skipped,
    }


def build_master_catalog():
    # 1. Core 6 Tiers (from omega_strategy_state.json)
    omega = read_json_safe(os.path.join(ROOT, "data", "omega_strategy_state.json"), {}) or {}
    core_tiers = []
    for t in (omega.get("ranked_tiers") or []):
        core_tiers.append({
            "sku": t.get("tier"),
            "name": t.get("role") or t.get("tier"),
            "group": "Core Sovereign Stack",
            "price_usd": float(t.get("price") or 0),
            "clicks_tracked": int(t.get("clicks") or 0),
        })

    # 2. 10 SaaS / B2B / Advisory Streams (from revenue_streams_10_catalog.json)
    s10 = read_json_safe(os.path.join(ROOT, "data", "revenue_streams_10_catalog.json"), {}) or {}
    saas_streams = []
    for s in (s10.get("streams") or []):
        saas_streams.append({
            "sku": s.get("sku"),
            "name": s.get("name"),
            "group": s.get("category") or "SaaS/B2B",
            "price_usd": round((s.get("price_cents") or 0) / 100.0, 2),
            "billing": s.get("interval") or "one-time",
        })

    # 3. 9 Deduplicated Merch SKUs (Printify/Printful + Vistaprint)
    merch_by_sku = {}
    for rel in (os.path.join("modules", "merch_store_engine.py"), os.path.join("modules", "omega_visual_and_merch_rollout.py")):
        fp = os.path.join(ROOT, rel)
        if not os.path.exists(fp):
            continue
        txt = open(fp, encoding="utf-8-sig", errors="replace").read()
        for m in re.findall(r'\{[^{}]*?"sku"\s*:\s*"([^"]+)"[^{}]*?\}', txt):
            pass
        for blk in re.findall(r'\{[^{}]*?"sku"\s*:\s*"[^"]+"[^{}]*?\}', txt):
            sku_m = re.search(r'"sku"\s*:\s*"([^"]+)"', blk)
            name_m = re.search(r'"name"\s*:\s*"([^"]+)"', blk)
            price_m = re.search(r'"(?:price_usd|retail_usd)"\s*:\s*([0-9.]+)', blk)
            prov_m = re.search(r'"provider"\s*:\s*"([^"]+)"', blk)
            if sku_m and sku_m.group(1) not in merch_by_sku:
                merch_by_sku[sku_m.group(1)] = {
                    "sku": sku_m.group(1),
                    "name": name_m.group(1) if name_m else sku_m.group(1),
                    "group": "Merchandise",
                    "price_usd": float(price_m.group(1)) if price_m else 0.0,
                    "provider": prov_m.group(1) if prov_m else "vistaprint",
                }

    catalog = {
        "org": "Oracle Systems LLC",
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "total_skus": len(core_tiers) + len(saas_streams) + len(merch_by_sku),
        "core_tiers": core_tiers,
        "saas_and_b2b_streams": saas_streams,
        "merchandise_skus": list(merch_by_sku.values()),
    }
    with open(MASTER_CATALOG_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog, f, indent=2)
    return catalog


def classify_repo_modules():
    buckets = {
        "core_ai_monday": [],
        "billing_and_storefront": [],
        "b2b_crm_and_gmail": [],
        "media_4d5d_youtube": [],
        "merch_engine": [],
        "quant_crypto_localai": [],
        "infra_and_watchdogs": [],
        "other": [],
    }
    for dp, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "venv", ".venv", "node_modules", "backups", "deliverables", "vault")]
        for fn in sorted(files):
            if not fn.endswith((".py", ".ps1")):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), ROOT)
            low = rel.lower()
            if "assimilated_core" in low or any(k in low for k in ("alpha", "arb", "btc", "crypto", "binance", "kraken", "wallet")):
                buckets["quant_crypto_localai"].append(rel)
            elif any(k in low for k in ("monday", "holo", "sovereign_env")):
                buckets["core_ai_monday"].append(rel)
            elif any(k in low for k in ("stripe", "revenue", "store", "daemon", "funnel", "billing", "catalog")):
                buckets["billing_and_storefront"].append(rel)
            elif any(k in low for k in ("crm", "b2b", "lead", "gmail", "pronode", "outreach", "reply")):
                buckets["b2b_crm_and_gmail"].append(rel)
            elif any(k in low for k in ("youtube", "vault", "aura", "render", "tarot", "oracle_art", "oracle_audio", "webgl")):
                buckets["media_4d5d_youtube"].append(rel)
            elif "merch" in low:
                buckets["merch_engine"].append(rel)
            elif any(k in low for k in ("watchdog", "tunnel", "backup", "disaster", "supervisor", "assimilate", "fix", "deploy")):
                buckets["infra_and_watchdogs"].append(rel)
            else:
                buckets["other"].append(rel)
    return buckets


def probe_endpoints():
    checks = {
        "local_ollama_11434": "http://127.0.0.1:11434/api/tags",
        "local_daemon_8000": "http://127.0.0.1:8000/api/health",
        "local_monday_8008": "http://127.0.0.1:8008/api/entity/status",
        "local_hub_8010": "http://127.0.0.1:8010/api/streams/status",
        "render_gateway_catalog": RENDER_URL,
    }
    out = {}
    for name, url in checks.items():
        try:
            r = requests.get(url, timeout=6.0)
            out[name] = f"HTTP_{r.status_code}"
        except Exception as ex:
            out[name] = f"OFFLINE ({type(ex).__name__})"
    return out


def collect_verified_business_snapshot():
    ya = read_json_safe(os.path.join(ROOT, "data", "youtube_analytics.json"), {}) or {}
    yt_tot = ya.get("totals") or {}
    b2b = read_json_safe(os.path.join(ROOT, "data", "verified_b2b_agency_leads.json"), {}) or {}
    ledger = read_json_safe(os.path.join(ROOT, "data", "live_business_ledger.json"), {}) or {}

    crm_real = {"total_real": 0, "replied": []}
    if os.path.exists(CRM_DB):
        try:
            with sqlite3.connect(CRM_DB) as con:
                con.row_factory = sqlite3.Row
                rows = [dict(r) for r in con.execute("SELECT id, company, email, stage, deal_value FROM prospects WHERE stage != 'ARCHIVED_SANDBOX'").fetchall()]
            crm_real["total_real"] = len(rows)
            crm_real["replied"] = [r for r in rows if (r.get("stage") or "").upper() == "REPLIED"]
        except Exception:
            pass

    return {
        "youtube_videos_tracked": yt_tot.get("videos", 0),
        "youtube_total_views": yt_tot.get("views", 0),
        "youtube_total_likes": yt_tot.get("likes", 0),
        "verified_b2b_direct_emails": b2b.get("verified_direct_email_count", 0),
        "crm_real_prospects": crm_real["total_real"],
        "crm_real_replied": crm_real["replied"],
        "stripe_ledger_mode": ((ledger.get("stripe_live_ledger") or {}).get("mode")) or "check_port_8010",
        "render_gateway": RENDER_URL,
    }


def sync_manifest_to_monday_memory(manifest):
    if not os.path.exists(MEM_DB):
        return False
    now_utc = datetime.now(timezone.utc).isoformat()
    cat = manifest["master_catalog_counts"]
    snap = manifest["business_snapshot"]
    summary = (
        f"Oracle Systems LLC assimilated stack: {cat['total_skus']} total SKUs "
        f"({cat['core_tiers']} core, {cat['saas_b2b']} SaaS/B2B, {cat['merch']} merch), "
        f"{manifest['localai_assimilation']['imported_count']} LocalAI_Core modules assimilated, "
        f"Render gateway {snap['render_gateway']}, "
        f"YouTube {snap['youtube_videos_tracked']} videos / {snap['youtube_total_views']} views, "
        f"{snap['verified_b2b_direct_emails']} verified B2B emails, "
        f"{len(snap['crm_real_replied'])} real REPLIED CRM lead(s)."
    )
    try:
        with sqlite3.connect(MEM_DB) as con:
            con.execute("CREATE TABLE IF NOT EXISTS user_profile (field TEXT PRIMARY KEY, value TEXT NOT NULL, updated_utc TEXT NOT NULL)")
            con.execute(
                "INSERT INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?) "
                "ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc",
                ("assimilated_corporate_stack", summary[:400], now_utc),
            )
            con.execute(
                "INSERT INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?) "
                "ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc",
                ("render_public_gateway", RENDER_URL, now_utc),
            )
        return True
    except Exception:
        return False


def main():
    localai = assimilate_localai_modules()
    catalog = build_master_catalog()
    buckets = classify_repo_modules()
    endpoints = probe_endpoints()
    snap = collect_verified_business_snapshot()

    manifest = {
        "org": "Oracle Systems LLC",
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "localai_assimilation": {
            "source_exists": localai["source_exists"],
            "imported_count": len(localai["imported"]),
            "imported_files": [x["file"] for x in localai["imported"]],
            "quarantined_count": len(localai["quarantined"]),
            "quarantined_files": [x["file"] for x in localai["quarantined"]],
            "syntax_skipped_count": len(localai["syntax_skipped"]),
        },
        "master_catalog_counts": {
            "total_skus": catalog["total_skus"],
            "core_tiers": len(catalog["core_tiers"]),
            "saas_b2b": len(catalog["saas_and_b2b_streams"]),
            "merch": len(catalog["merchandise_skus"]),
        },
        "module_domain_counts": {k: len(v) for k, v in buckets.items()},
        "endpoints": endpoints,
        "business_snapshot": snap,
    }

    with open(MANIFEST_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)

    mem_ok = sync_manifest_to_monday_memory(manifest)
    manifest["monday_sqlite_synced"] = mem_ok

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    md = [
        "# Oracle Systems LLC — Master Assimilation Report",
        f"Updated UTC: `{manifest['updated_utc']}`",
        "",
        "## Endpoints & Gateways",
    ]
    for k, v in endpoints.items():
        md.append(f"- **{k}**: `{v}`")
    md += [
        "",
        "## Unified Catalog & Modules",
        f"- **Total Unified SKUs:** {catalog['total_skus']} ({len(catalog['core_tiers'])} Core + {len(catalog['saas_and_b2b_streams'])} SaaS/B2B + {len(catalog['merchandise_skus'])} Merch)",
        f"- **LocalAI_Core Assimilated:** {len(localai['imported'])} module(s) into `modules/assimilated_core/` | Quarantined conflicts: {len(localai['quarantined'])}",
        f"- **M.O.N.D.A.Y. SQLite Profile Synced:** `{mem_ok}`",
        "",
        "## Verified Business Snapshot",
        f"- **YouTube:** {snap['youtube_videos_tracked']} videos tracked | {snap['youtube_total_views']} views | {snap['youtube_total_likes']} likes",
        f"- **B2B Direct Email Leads:** {snap['verified_b2b_direct_emails']} verified agencies",
        f"- **Real CRM Prospects:** {snap['crm_real_prospects']} total | {len(snap['crm_real_replied'])} real REPLIED",
    ]
    with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md) + "\n")

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()