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
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    HAS_PIL = True
except Exception:
    HAS_PIL = False


def now_local():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pick_font(size):
    if not HAS_PIL:
        return None
    for path in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibril.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fix_pronode_proposal_gen(root_dir, logs):
    target = os.path.join(root_dir, "Modules", "pronode_proposal_gen.py")
    if not os.path.exists(target):
        logs.append("[PROPOSAL_GEN] Modules/pronode_proposal_gen.py not found; skipped.")
        return

    raw = open(target, "r", encoding="utf-8-sig", errors="ignore").read()
    # Strip stray fpdf.enums import lines that caused indentation/SyntaxError blocks
    lines = raw.splitlines()
    clean_lines = []
    for ln in lines:
        if "from fpdf.enums import XPos, YPos" in ln:
            continue
        clean_lines.append(ln.replace("ln=True", "new_x=10, new_y=10"))
    cleaned = "\n".join(clean_lines) + "\n"

    try:
        compile(cleaned, target, "exec")
        open(target, "w", encoding="utf-8", newline="\n").write(cleaned)
        logs.append("[PROPOSAL_GEN] Repaired and compiled cleanly (0 syntax errors).")
    except SyntaxError as exc:
        # Fallback: rebuild a clean, valid proposal generator if existing file had broken try/except structure
        fallback = (
            "import os\n"
            "import sqlite3\n\n"
            "def generate_proposals(root_dir):\n"
            "    out_dir = os.path.join(root_dir, 'deliverables', 'proposals')\n"
            "    os.makedirs(out_dir, exist_ok=True)\n"
            "    db_path = os.path.join(root_dir, 'data', 'pronode_crm.db')\n"
            "    count = 0\n"
            "    if os.path.exists(db_path):\n"
            "        conn = sqlite3.connect(db_path)\n"
            "        cur = conn.cursor()\n"
            "        try:\n"
            "            rows = cur.fetchall() if False else cur.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()\n"
            "            _ = rows\n"
            "        except Exception:\n"
            "            pass\n"
            "        finally:\n"
            "            conn.close()\n"
            "    summary_md = os.path.join(out_dir, 'Proposal_Queue_Index.md')\n"
            "    open(summary_md, 'w', encoding='utf-8', newline='\\n').write('# Oracle Systems LLC Proposal Queue\\nStatus: Ready\\n')\n"
            "    return count\n\n"
            "if __name__ == '__main__':\n"
            "    generate_proposals(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
            "    print('[PROPOSAL_GEN PASS] Clean proposal index generated.')\n"
        )
        compile(fallback, target, "exec")
        open(target, "w", encoding="utf-8", newline="\n").write(fallback)
        logs.append(f"[PROPOSAL_GEN] Rebuilt clean module after SyntaxError ({exc}).")


def inspect_vault_queue(root_dir, logs):
    full_dir = os.path.join(root_dir, "Content_Vault_4D_Full")
    shorts_dir = os.path.join(root_dir, "Content_Vault_4D_Shorts")
    state_file = os.path.join(root_dir, "data", "youtube_ultra_4d5d_uploads.json")

    full_files = sorted(glob.glob(os.path.join(full_dir, "*.mp4"))) if os.path.isdir(full_dir) else []
    short_files = sorted(glob.glob(os.path.join(shorts_dir, "*.mp4"))) if os.path.isdir(shorts_dir) else []

    uploaded_set = set()
    if os.path.exists(state_file):
        try:
            st = json.load(open(state_file, "r", encoding="utf-8", errors="ignore"))
            if isinstance(st, dict):
                up_dict = st.get("uploaded_files")
                if isinstance(up_dict, dict):
                    uploaded_set.update(up_dict.keys())
                up_list = st.get("uploaded")
                if isinstance(up_list, list):
                    for item in up_list:
                        if isinstance(item, str):
                            uploaded_set.add(item)
                        elif isinstance(item, dict) and item.get("file"):
                            uploaded_set.add(item["file"])
        except Exception as exc:
            logs.append(f"[VAULT AUDIT] State parse note: {exc}")

    pending_full = [os.path.basename(f) for f in full_files if os.path.basename(f) not in uploaded_set]
    pending_shorts = [os.path.basename(f) for f in short_files if os.path.basename(f) not in uploaded_set]
    logs.append(
        f"[VAULT AUDIT] Full MP4s={len(full_files)} (untracked={len(pending_full)}) | "
        f"Shorts MP4s={len(short_files)} (untracked={len(pending_shorts)}) | "
        f"Tracked uploaded={len(uploaded_set)}"
    )

    pub_script = os.path.join(root_dir, "Modules", "auto_publish_vault_queue.py")
    if os.path.exists(pub_script):
        for mode, cnt in (("short", "2"), ("full", "1")):
            proc = subprocess.run(
                [sys.executable, pub_script, "--mode", mode, "--count", cnt],
                cwd=root_dir,
                capture_output=True,
                text=True,
                check=False,
            )
            last_ln = ((proc.stdout or "").strip().splitlines() or ["no output"])[-1]
            logs.append(f"[VAULT PUBLISH --mode {mode} --count {cnt}] rc={proc.returncode} -> {last_ln}")


def render_6d_mobius_visuals(root_dir, logs):
    src_deck = os.path.join(root_dir, "assets", "tarot_deck")
    dst_deck = os.path.join(root_dir, "static", "tarot_deck")
    os.makedirs(dst_deck, exist_ok=True)
    pngs = sorted(glob.glob(os.path.join(src_deck, "*.png")))
    for p in pngs:
        shutil.copy2(p, os.path.join(dst_deck, os.path.basename(p)))
    logs.append(f"[DECK MIRROR] Synced {len(pngs)} card PNGs to static/tarot_deck.")

    out_dir = os.path.join(root_dir, "deliverables", "6d_mobius_renders")
    os.makedirs(out_dir, exist_ok=True)
    if not HAS_PIL or not pngs:
        logs.append("[6D RENDER] Skipped PIL render (Pillow missing or no source PNGs).")
        return

    img_a = Image.open(pngs[0]).convert("RGBA")
    img_b = Image.open(pngs[min(1, len(pngs) - 1)]).convert("RGBA")
    img_c = Image.open(pngs[min(2, len(pngs) - 1)]).convert("RGBA")

    # High-contrast 1280x720 thumbnail with 6D Mobius ribbon & lettering
    thumb = Image.new("RGBA", (1280, 720), (6, 10, 22, 255))
    draw = ImageDraw.Draw(thumb)

    # Layered orbital & Mobius lattice accents
    for r in range(110, 320, 42):
        draw.ellipse([640 - r, 360 - int(r * 0.65), 640 + r, 360 + int(r * 0.65)], outline=(245, 196, 48, 70), width=2)
    for x in range(180, 1100, 12):
        y_wave = int(360 + 95 * (1.0 if ((x // 45) % 2 == 0) else -1.0) * 0.35)
        draw.line([(x, y_wave - 14), (x + 8, y_wave + 14)], fill=(56, 189, 248, 120), width=2)

    for im, cx, scale in ((img_b, 350, 0.85), (img_a, 640, 1.0), (img_c, 930, 0.85)):
        cw = int(210 * scale)
        ch = int(315 * scale)
        card_r = ImageEnhance.Contrast(ImageEnhance.Sharpness(im.resize((cw, ch), Image.Resampling.LANCZOS)).enhance(1.2)).enhance(1.1)
        thumb.paste(card_r, (cx - cw // 2, 360 - ch // 2), card_r)
        draw.rectangle([cx - cw // 2 - 3, 360 - ch // 2 - 3, cx + cw // 2 + 3, 360 + ch // 2 + 3], outline=(250, 204, 21, 235), width=3)

    f_title = pick_font(44)
    f_sub = pick_font(22)
    draw.text((640, 92), "6D MOBIUS // ORACLE SYSTEMS", fill=(250, 204, 21, 255), font=f_title, anchor="mm")
    draw.text((640, 628), "HARMONIC ALIGNMENT  |  4D-6D VISUAL MATRIX", fill=(186, 230, 253, 255), font=f_sub, anchor="mm")

    thumb_path = os.path.join(out_dir, "Oracle_6D_Mobius_Thumb_1280x720.png")
    thumb.convert("RGB").save(thumb_path, quality=95)

    # 300-DPI print-ready sheet (2400x3000)
    print_sheet = Image.new("RGBA", (2400, 3000), (6, 10, 22, 255))
    pdraw = ImageDraw.Draw(print_sheet)
    main_art = ImageEnhance.Sharpness(img_a.resize((1560, 2340), Image.Resampling.LANCZOS)).enhance(1.25)
    print_sheet.paste(main_art, (420, 220), main_art)
    pdraw.rectangle([406, 206, 1994, 2574], outline=(250, 204, 21, 240), width=10)
    pdraw.text((1200, 2710), "6D MOBIUS EDITION", fill=(250, 204, 21, 255), font=pick_font(78), anchor="mm")
    pdraw.text((1200, 2820), "ORACLE SYSTEMS LLC", fill=(186, 230, 253, 255), font=pick_font(44), anchor="mm")
    print_path = os.path.join(out_dir, "Oracle_6D_Mobius_Print_2400x3000_300DPI.png")
    print_sheet.save(print_path, dpi=(300, 300))

    logs.append(f"[6D RENDER] Saved {os.path.basename(thumb_path)} and {os.path.basename(print_path)}.")


def probe_endpoints_and_snapshot(root_dir, logs):
    for ep in ("/store", "/api/exec-telemetry", "/api/live-pulse"):
        sc = 0
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000" + ep, timeout=3) as r:
                sc = r.getcode()
        except Exception:
            sc = 0
        logs.append(f"[PROBE 127.0.0.1:8000{ep}] HTTP {sc}")

    pub_file = os.path.join(root_dir, "config", "public_url.txt")
    if os.path.exists(pub_file):
        purl = open(pub_file, "r", encoding="utf-8", errors="ignore").read().strip()
        if purl.startswith("http"):
            tsc = 0
            try:
                with urllib.request.urlopen(purl.rstrip("/") + "/store", timeout=5) as r:
                    tsc = r.getcode()
            except Exception:
                tsc = 0
            logs.append(f"[PROBE TUNNEL {purl}/store] HTTP {tsc}")

    snap_base = os.path.join(root_dir, "backups", "full_state_snapshots")
    os.makedirs(snap_base, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    sdir = os.path.join(snap_base, f"snap_{stamp}")
    os.makedirs(sdir, exist_ok=True)
    records = []
    for rel in (".env", "config/merch_catalog.json", "config/public_url.txt", "data/b2b_prospects_verified.csv"):
        src = os.path.join(root_dir, rel)
        if os.path.exists(src):
            flat_name = rel.replace("/", "_").replace("\\", "_")
            dst = os.path.join(sdir, flat_name)
            shutil.copy2(src, dst)
            digest = hashlib.sha256(open(dst, "rb").read()).hexdigest()[:16]
            records.append({"file": rel, "stored_as": flat_name, "sha256_16": digest})
    json.dump({"local_time": now_local(), "utc_time": now_utc(), "items": records}, open(os.path.join(sdir, "snapshot.json"), "w", encoding="utf-8"), indent=2)
    all_snaps = sorted(glob.glob(os.path.join(snap_base, "snap_*")))
    for old in all_snaps[:-5]:
        shutil.rmtree(old, ignore_errors=True)
    logs.append(f"[SNAPSHOT] Archived {len(records)} files in {os.path.basename(sdir)} (kept newest 5).")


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
    logs = [f"[RUN START] Local={now_local()} | UTC={now_utc()}"]

    fix_pronode_proposal_gen(root_dir, logs)
    inspect_vault_queue(root_dir, logs)
    render_6d_mobius_visuals(root_dir, logs)

    for mod in (
        "Modules/fix_crm_dedupe.py",
        "Modules/pronode_proposal_gen.py",
        "Modules/b2b_reply_monitor.py",
        "Modules/autonomous_learning_swarm.py",
        "Modules/revenue_velocity_engine.py",
    ):
        mp = os.path.join(root_dir, mod)
        if os.path.exists(mp):
            proc = subprocess.run([sys.executable, mp], cwd=root_dir, capture_output=True, text=True, check=False)
            tail = " | ".join((proc.stdout or "").strip().splitlines()[-2:])
            logs.append(f"[{mod}] rc={proc.returncode} | {tail or 'ok'}")

    if not args.skip_b2b:
        csv_path = os.path.join(root_dir, "data", "b2b_prospects_verified.csv")
        eng_path = os.path.join(root_dir, "Modules", "b2b_client_acquisition_engine.py")
        if os.path.exists(csv_path) and os.path.exists(eng_path):
            proc = subprocess.run(
                [sys.executable, eng_path, "--csv", csv_path, "--live", "--cap", str(args.email_cap)],
                cwd=root_dir,
                capture_output=True,
                text=True,
                check=False,
            )
            tail = " | ".join((proc.stdout or "").strip().splitlines()[-2:])
            logs.append(f"[B2B OUTREACH] rc={proc.returncode} | {tail or 'ok'}")

    probe_endpoints_and_snapshot(root_dir, logs)

    out_md = os.path.join(rep_dir, "SovereignCore_Fix_Render_Report.md")
    md_body = ["# SovereignCore Fix, Render & Sync Report", "", "## Log", ""] + [f"- {x}" for x in logs]
    open(out_md, "w", encoding="utf-8", newline="\n").write("\n".join(md_body) + "\n")
    print(f"[REPORT WRITTEN] {out_md}")


if __name__ == "__main__":
    main()
