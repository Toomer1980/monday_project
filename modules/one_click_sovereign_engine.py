import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import urllib.request

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont
    HAS_PIL = True
except Exception:
    HAS_PIL = False


def utc_now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_now_str():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_font(size):
    if not HAS_PIL:
        return None
    for fp in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibril.ttf",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def run_module(root_dir, rel_path, extra_args=None, logs=None):
    target = os.path.join(root_dir, rel_path)
    if not os.path.exists(target):
        msg = f"[SKIP] Missing module: {rel_path}"
        if logs is not None:
            logs.append(msg)
        return 1
    cmd = [sys.executable, target] + (extra_args or [])
    proc = subprocess.run(cmd, cwd=root_dir, capture_output=True, text=True, check=False)
    tail_out = " | ".join((proc.stdout or "").strip().splitlines()[-3:])
    tail_err = " | ".join((proc.stderr or "").strip().splitlines()[-2:])
    msg = f"[MOD {rel_path}] rc={proc.returncode} | out={tail_out or 'none'}"
    if proc.returncode != 0 and tail_err:
        msg += f" | err={tail_err}"
    if logs is not None:
        logs.append(msg)
    return proc.returncode


def sanitize_env(root_dir, logs):
    env_path = os.path.join(root_dir, ".env")
    if not os.path.exists(env_path):
        logs.append("[ENV] .env not found; skipped cleanup.")
        return
    placeholders = ("YOUR_X_OAUTH2_USER_TOKEN", "YOUR_LINKEDIN_ACCESS_TOKEN", "YOUR_MEMBER_ID")
    lines = open(env_path, "r", encoding="utf-8", errors="ignore").read().splitlines()
    filtered = [ln for ln in lines if not any(p in ln for p in placeholders)]
    removed = len(lines) - len(filtered)
    if removed > 0 and filtered:
        open(env_path, "w", encoding="utf-8", newline="\n").write("\n".join(filtered) + "\n")
    configured = []
    for k in ("STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET", "YOUTUBE_API_KEY", "TELEGRAM_BOT_TOKEN"):
        if any(ln.startswith(k + "=") and len(ln.split("=", 1)[1].strip()) > 6 for ln in filtered):
            configured.append(k)
    logs.append(f"[ENV] Removed {removed} placeholder line(s) | Configured keys: {', '.join(configured) or 'none'}")


def repair_proposal_gen(root_dir, logs):
    prop_py = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if not os.path.exists(prop_py):
        logs.append("[PROPOSAL_GEN] Not found; skipped.")
        return
    raw = open(prop_py, "r", encoding="utf-8", errors="ignore").read()
    cleaned = re.sub(r"^\s*from fpdf\.enums import XPos, YPos\s*#?\s*noqa\s*\r?\n", "", raw, flags=re.M)
    cleaned = cleaned.replace("ln=True", "new_x=10, new_y=10")
    try:
        compile(cleaned, prop_py, "exec")
        open(prop_py, "w", encoding="utf-8", newline="\n").write(cleaned)
        logs.append("[PROPOSAL_GEN] Verified clean syntax and updated cell positioning args.")
    except SyntaxError as exc:
        logs.append(f"[PROPOSAL_GEN] Syntax check reported: {exc}")


def mirror_cards_and_build_assets(root_dir, logs):
    src_deck = os.path.join(root_dir, "assets", "tarot_deck")
    dst_deck = os.path.join(root_dir, "static", "tarot_deck")
    os.makedirs(dst_deck, exist_ok=True)
    png_files = sorted(glob.glob(os.path.join(src_deck, "*.png")))
    copied = 0
    for src in png_files:
        shutil.copy2(src, os.path.join(dst_deck, os.path.basename(src)))
        copied += 1
    logs.append(f"[CARDS] Mirrored {copied} PNG asset(s) to static/tarot_deck.")

    merch_dir = os.path.join(root_dir, "deliverables", "merch_print_ready")
    brand_dir = os.path.join(root_dir, "deliverables", "youtube_branding")
    cfg_dir = os.path.join(root_dir, "config")
    static_dir = os.path.join(root_dir, "static")
    os.makedirs(merch_dir, exist_ok=True)
    os.makedirs(brand_dir, exist_ok=True)
    os.makedirs(cfg_dir, exist_ok=True)

    if HAS_PIL and png_files:
        primary = Image.open(png_files[0]).convert("RGBA")
        secondary = Image.open(png_files[min(1, len(png_files) - 1)]).convert("RGBA")
        tertiary = Image.open(png_files[min(2, len(png_files) - 1)]).convert("RGBA")

        # 1024x1024 channel avatar
        av = Image.new("RGBA", (1024, 1024), (8, 13, 28, 255))
        p_fit = ImageEnhance.Sharpness(primary.resize((640, 960), Image.Resampling.LANCZOS)).enhance(1.15)
        av.paste(p_fit, ((1024 - 640) // 2, 32), p_fit)
        d_av = ImageDraw.Draw(av)
        d_av.ellipse([18, 18, 1006, 1006], outline=(234, 179, 8, 230), width=10)
        av_path = os.path.join(brand_dir, "OracleSystems_Avatar_1024x1024.png")
        av.convert("RGB").save(av_path, quality=95)

        # 2560x1440 channel banner
        bn = Image.new("RGBA", (2560, 1440), (8, 13, 28, 255))
        d_bn = ImageDraw.Draw(bn)
        for idx, (im, cx) in enumerate([(secondary, 880), (primary, 1280), (tertiary, 1680)]):
            c_fit = ImageEnhance.Sharpness(im.resize((260, 390), Image.Resampling.LANCZOS)).enhance(1.15)
            bn.paste(c_fit, (cx - 130, 525), c_fit)
            d_bn.rectangle([cx - 132, 523, cx + 132, 917], outline=(234, 179, 8, 220), width=3)
        d_bn.text((1280, 455), "ORACLE SYSTEMS // 4D & 5D COLLECTIVE", fill=(250, 204, 21, 255), font=load_font(56), anchor="mm")
        d_bn.text((1280, 965), "DAILY SHORTS  |  FULL READINGS  |  STORE & AUTOMATION", fill=(186, 230, 253, 255), font=load_font(28), anchor="mm")
        bn_path = os.path.join(brand_dir, "OracleSystems_Banner_2560x1440.png")
        bn.convert("RGB").save(bn_path, quality=95)

        # 300-DPI print-ready merch files
        specs = [
            (primary, "ORC_TEE_Primary_3600x4800_300DPI.png", (3600, 4800), "ORACLE SYSTEMS // 4D COLLECTIVE"),
            (tertiary, "ORC_MUG_Wrap_2475x1155_300DPI.png", (2475, 1155), "ORACLE SYSTEMS LLC"),
        ]
        for im, fname, sz, label in specs:
            cv = Image.new("RGBA", sz, (0, 0, 0, 0))
            d_cv = ImageDraw.Draw(cv)
            w, h = sz
            if w > h:
                pw = int(h * 0.65)
                pf = im.resize((pw, h - 120), Image.Resampling.LANCZOS)
                cv.paste(pf, (110, 60), pf)
                cv.paste(pf, (w - pw - 110, 60), pf)
                d_cv.text((w // 2, h // 2), label, fill=(250, 204, 21, 255), font=load_font(60), anchor="mm")
            else:
                pf = im.resize((2500, 3750), Image.Resampling.LANCZOS)
                cv.paste(pf, ((w - 2500) // 2, 240), pf)
                d_cv.text((w // 2, 4320), label, fill=(250, 204, 21, 255), font=load_font(96), anchor="mm")
            cv.save(os.path.join(merch_dir, fname), dpi=(300, 300))

        logs.append("[ASSETS] Generated 1024x1024 avatar, 2560x1440 banner, and 300-DPI merch files.")
    else:
        logs.append("[ASSETS] Skipped image synthesis (Pillow unavailable or no PNGs in assets/tarot_deck).")

    catalog = {
        "updated_utc": utc_now_iso(),
        "brand": "Oracle Systems LLC",
        "skus": [
            {"sku": "ORC-TEE-SOFT", "name": "4D Softstyle Unisex Tee", "base_cost_usd": 5.14, "retail_usd": 34.99, "url": "https://www.vistaprint.com/clothing-bags/t-shirts/gildan-r-softstyle-r-unisex-t-shirt"},
            {"sku": "ORC-TEE-PREM", "name": "Bella+Canvas Ultra-Soft Tee", "base_cost_usd": 8.53, "retail_usd": 39.99, "url": "https://www.vistaprint.com/clothing-bags/t-shirts/bella-canvas-r-ultra-soft-jersey-unisex-t-shirt"},
            {"sku": "ORC-MUG-11W", "name": "11oz Custom Ceramic Mug", "base_cost_usd": 2.51, "retail_usd": 19.99, "url": "https://www.vistaprint.com/photo-gifts/personalized-mugs"},
            {"sku": "ORC-MUG-11B", "name": "11oz Traditional Black Mug", "base_cost_usd": 4.20, "retail_usd": 24.99, "url": "https://www.vistaprint.com/promotional-products/drinkware/mugs/11-oz-traditional-ceramic-coffee-mugs"},
        ],
    }
    json.dump(catalog, open(os.path.join(cfg_dir, "merch_catalog.json"), "w", encoding="utf-8"), indent=2)

    cards_html = "".join(
        f"<div style='border:1px solid #334155;border-radius:10px;padding:14px;background:#0f172a;'>"
        f"<div style='color:#facc15;font-weight:700;font-size:18px;'>${s['retail_usd']:.2f}</div>"
        f"<div style='color:#f8fafc;font-weight:600;margin:4px 0;'>{s['name']}</div>"
        f"<div style='color:#94a3b8;font-size:12px;margin-bottom:10px;'>SKU: {s['sku']} | Base: ${s['base_cost_usd']:.2f}</div>"
        f"<a href='{s['url']}' target='_blank' style='color:#38bdf8;font-size:12px;text-decoration:none;'>View Product on VistaPrint</a></div>"
        for s in catalog["skus"]
    )
    showcase_html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Oracle Systems Merch</title></head>"
        "<body style='background:#020617;color:#e2e8f0;font-family:Segoe UI,sans-serif;padding:24px;'>"
        "<h1 style='color:#facc15;margin-bottom:6px;'>Oracle Systems LLC - Merch Showcase</h1>"
        "<p style='color:#94a3b8;margin-top:0;'>Print-ready 300-DPI designs prepared for fulfillment.</p>"
        f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;'>{cards_html}</div>"
        "</body></html>"
    )
    open(os.path.join(static_dir, "merch_showcase.html"), "w", encoding="utf-8", newline="\n").write(showcase_html)
    logs.append("[MERCH] Wrote config/merch_catalog.json and static/merch_showcase.html.")


def self_replicate_snapshot(root_dir, logs):
    snap_root = os.path.join(root_dir, "backups", "self_replication")
    os.makedirs(snap_root, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap_dir = os.path.join(snap_root, f"snapshot_{stamp}")
    os.makedirs(snap_dir, exist_ok=True)
    manifest = {"created_local": local_now_str(), "created_utc": utc_now_iso(), "files": []}
    for rel in (".env", "config/merch_catalog.json", "config/public_url.txt", "data/b2b_prospects_verified.csv"):
        src = os.path.join(root_dir, rel)
        if os.path.exists(src):
            dst_name = rel.replace("/", "_").replace("\\", "_")
            dst = os.path.join(snap_dir, dst_name)
            shutil.copy2(src, dst)
            h = hashlib.sha256(open(dst, "rb").read()).hexdigest()[:16]
            manifest["files"].append({"source": rel, "backup": dst_name, "sha256_16": h})
    json.dump(manifest, open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8"), indent=2)
    # Keep newest 5 snapshots so disk usage stays lean
    snaps = sorted(glob.glob(os.path.join(snap_root, "snapshot_*")))
    for old_s in snaps[:-5]:
        shutil.rmtree(old_s, ignore_errors=True)
    logs.append(f"[SELF-REPLICATE] Saved {len(manifest['files'])} critical files to {os.path.basename(snap_dir)} (retaining last 5).")


def probe_services(root_dir, logs):
    # Check local Port 8000 endpoints
    for ep in ("/store", "/api/exec-telemetry", "/api/live-pulse"):
        code = 0
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000" + ep, timeout=3) as resp:
                code = resp.getcode()
        except Exception:
            code = 0
        logs.append(f"[PROBE LOCAL] http://127.0.0.1:8000{ep} -> HTTP {code}")

    # Check Ollama local endpoint if reachable
    ollama_status = "unreachable"
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as resp:
            if resp.getcode() == 200:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                models = [m.get("name", "") for m in (data.get("models") or [])][:5]
                ollama_status = f"online ({', '.join(models) or '0 models'})"
    except Exception:
        ollama_status = "offline/not running"
    logs.append(f"[PROBE OLLAMA] http://127.0.0.1:11434 -> {ollama_status}")

    # Check active tunnel URL if present
    pub_file = os.path.join(root_dir, "config", "public_url.txt")
    if os.path.exists(pub_file):
        purl = open(pub_file, "r", encoding="utf-8", errors="ignore").read().strip()
        if purl.startswith("http"):
            tcode = 0
            try:
                with urllib.request.urlopen(purl.rstrip("/") + "/store", timeout=5) as resp:
                    tcode = resp.getcode()
            except Exception:
                tcode = 0
            logs.append(f"[PROBE TUNNEL] {purl}/store -> HTTP {tcode}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"C:\Users\toome\Desktop\SovereignCore")
    ap.add_argument("--skip-b2b", action="store_true")
    ap.add_argument("--email-cap", type=int, default=10)
    args = ap.parse_args()

    root_dir = args.root
    os.makedirs(root_dir, exist_ok=True)
    os.chdir(root_dir)
    rep_dir = os.path.join(root_dir, "reports")
    os.makedirs(rep_dir, exist_ok=True)
    logs = [f"[START] Oracle Systems LLC One-Click Master Engine @ {local_now_str()}"]

    sanitize_env(root_dir, logs)
    repair_proposal_gen(root_dir, logs)
    mirror_cards_and_build_assets(root_dir, logs)

    # Run YouTube vault uploader with valid --mode flag if script exists
    pub_script = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    if os.path.exists(pub_script):
        run_module(root_dir, "Modules/auto_publish_vault_queue.py", ["--mode", "short", "--count", "2"], logs)
        run_module(root_dir, "Modules/auto_publish_vault_queue.py", ["--mode", "full", "--count", "1"], logs)
    else:
        logs.append("[SKIP] Modules/auto_publish_vault_queue.py not present.")

    # Run CRM, proposal builder, outreach, reply monitor, UCB1 swarm, and velocity modules when present
    run_module(root_dir, "Modules/fix_crm_dedupe.py", None, logs)
    run_module(root_dir, "Modules/pronode_proposal_gen.py", None, logs)
    if not args.skip_b2b:
        csv_p = os.path.join(root_dir, "data", "b2b_prospects_verified.csv")
        if os.path.exists(csv_p):
            run_module(root_dir, "Modules/b2b_client_acquisition_engine.py", ["--csv", csv_p, "--live", "--cap", str(args.email_cap)], logs)
        else:
            logs.append("[SKIP] data/b2b_prospects_verified.csv not found.")
    run_module(root_dir, "Modules/b2b_reply_monitor.py", None, logs)
    run_module(root_dir, "Modules/autonomous_learning_swarm.py", None, logs)
    run_module(root_dir, "Modules/revenue_velocity_engine.py", None, logs)

    probe_services(root_dir, logs)
    self_replicate_snapshot(root_dir, logs)

    # Also summarize CRM counts if SQLite DB exists
    crm_db = os.path.join(root_dir, "data", "pronode_crm.db")
    if os.path.exists(crm_db):
        try:
            conn = sqlite3.connect(crm_db)
            cur = conn.cursor()
            tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            logs.append(f"[CRM DB] Tables in pronode_crm.db: {', '.join(tables) or 'none'}")
            conn.close()
        except Exception as exc:
            logs.append(f"[CRM DB] Read note: {exc}")

    report_path = os.path.join(rep_dir, "One_Click_Master_Report.md")
    md_lines = [
        "# Oracle Systems LLC — One-Click Master Automation Report",
        f"Generated: {local_now_str()} ({utc_now_iso()})",
        "",
        "## Execution Log",
        "",
    ] + [f"- {entry}" for entry in logs]
    open(report_path, "w", encoding="utf-8", newline="\n").write("\n".join(md_lines) + "\n")
    print(f"[DONE] Report written to {report_path}")


if __name__ == "__main__":
    main()
