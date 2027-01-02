import datetime as dt, glob, json, os, re, shutil, subprocess, sys, requests

P = r"C:\Users\toome\Desktop\SovereignCore"
os.chdir(P)
REP_DIR = os.path.join(P, "reports")
os.makedirs(REP_DIR, exist_ok=True)
LOG_MD = os.path.join(REP_DIR, "Zero_Click_Omega_Log.md")
logs = []

def log(msg):
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    logs.append(line)

def run_py(rel_mod, args=None):
    mp = os.path.join(P, rel_mod)
    if not os.path.exists(mp):
        log(f"SKIP missing: {rel_mod}")
        return 1
    cmd = [sys.executable, mp] + (args or [])
    r = subprocess.run(cmd, cwd=P, capture_output=True, text=True, check=False)
    out_tail = (r.stdout or "").strip().splitlines()[-4:]
    err_tail = (r.stderr or "").strip().splitlines()[-3:]
    log(f"RUN {rel_mod} -> rc={r.returncode} | {' ; '.join(out_tail)}")
    if r.returncode != 0 and err_tail:
        log(f"ERR {rel_mod} -> {' ; '.join(err_tail)}")
    return r.returncode

# 1. Clean .env placeholder tokens & verify live keys
env_p = os.path.join(P, ".env")
if os.path.exists(env_p):
    bad = ("YOUR_X_OAUTH2_USER_TOKEN", "YOUR_LINKEDIN_ACCESS_TOKEN", "YOUR_MEMBER_ID")
    raw = open(env_p, "r", encoding="utf-8", errors="ignore").read().splitlines()
    kept = [x for x in raw if not any(b in x for b in bad)]
    if len(kept) != len(raw) and kept:
        open(env_p, "w", encoding="utf-8", newline="\n").write("\n".join(kept) + "\n")
    keys_present = []
    for k in ("STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET", "YOUTUBE_API_KEY", "TELEGRAM_BOT_TOKEN"):
        if any(ln.startswith(k + "=") and len(ln.split("=", 1)[1].strip()) > 6 for ln in kept):
            keys_present.append(k)
    log(f"ENV check -> cleaned={len(raw)-len(kept)} | active_keys={','.join(keys_present) or 'none'}")

# 2. Fix pronode_proposal_gen.py SyntaxError cleanly
pg = os.path.join(P, "Modules", "pronode_proposal_gen.py")
if os.path.exists(pg):
    src = open(pg, "r", encoding="utf-8", errors="ignore").read()
    fixed = re.sub(r"^\s*from fpdf\.enums import XPos, YPos\s*#?\s*noqa\s*\r?\n", "", src, flags=re.M)
    fixed = fixed.replace("ln=True", "new_x=10, new_y=10")
    try:
        compile(fixed, pg, "exec")
        open(pg, "w", encoding="utf-8", newline="\n").write(fixed)
        log("PROPOSAL_GEN -> compiled clean (0 syntax errors)")
    except SyntaxError as e:
        log(f"PROPOSAL_GEN syntax warning: {e}")

# 3. Mirror ray-traced cards + build 300-DPI merch & YouTube branding
src_d = os.path.join(P, "assets", "tarot_deck")
dst_d = os.path.join(P, "static", "tarot_deck")
os.makedirs(dst_d, exist_ok=True)
cnt = 0
for f in glob.glob(os.path.join(src_d, "*.png")):
    shutil.copy2(f, os.path.join(dst_d, os.path.basename(f)))
    cnt += 1
log(f"CARDS mirrored -> {cnt} PNGs in static/tarot_deck")

run_py("Modules/omega_visual_and_merch_rollout.py")

# 4. Run YouTube vault uploader with valid --mode flag (short/full)
pub = os.path.join(P, "Modules", "auto_publish_vault_queue.py")
if os.path.exists(pub):
    run_py("Modules/auto_publish_vault_queue.py", ["--mode", "short", "--count", "2"])
    run_py("Modules/auto_publish_vault_queue.py", ["--mode", "full", "--count", "1"])

# 5. CRM dedupe, B2B live outreach, reply monitor, UCB1 swarm & velocity
run_py("Modules/fix_crm_dedupe.py")
run_py("Modules/pronode_proposal_gen.py")
run_py("Modules/b2b_client_acquisition_engine.py", ["--csv", os.path.join(P, "data", "b2b_prospects_verified.csv"), "--live", "--cap", "10"])
run_py("Modules/b2b_reply_monitor.py")
run_py("Modules/autonomous_learning_swarm.py")
run_py("Modules/revenue_velocity_engine.py")

# 6. Check local server & tunnel status without blocking
st_8000 = 0
for ep in ("/store", "/api/exec-telemetry", "/api/live-pulse"):
    try:
        sc = requests.get("http://127.0.0.1:8000" + ep, timeout=3).status_code
    except Exception:
        sc = 0
    log(f"LOCAL http://127.0.0.1:8000{ep} -> HTTP {sc}")

pub_txt = os.path.join(P, "config", "public_url.txt")
if os.path.exists(pub_txt):
    purl = open(pub_txt, "r", encoding="utf-8", errors="ignore").read().strip()
    try:
        psc = requests.get(purl.rstrip("/") + "/store", timeout=6).status_code
    except Exception:
        psc = 0
    log(f"TUNNEL {purl}/store -> HTTP {psc}")

# 7. Write Markdown report
md = [
    "# Oracle Systems LLC — Zero-Click Automation & Diagnostic Report",
    "",
    "## What Automated Scripts Can vs. Cannot Do Without Human Action",
    "- **Automated with Zero Clicks:** CRM deduplication, B2B outreach via Gmail API, inbox reply scanning, 300-DPI merch print artwork generation, YouTube avatar/banner rendering, UCB1 offer optimization, local file/report updates, Google Drive sync, and GitHub pushes.",
    "- **Requires Your Direct Browser/Payment/Auth Action:** Purchasing a domain name with payment card/billing authorization, provisioning a paid DigitalOcean VPS with billing/SSH setup, interactive Google OAuth consent approval when tokens are revoked/expired, and external web sign-ins (Hootsuite, PandaDoc client signing, YouTube Studio uploads, Google Ads billing).",
    "",
    "## Execution Log",
    "",
] + [f"- {x}" for x in logs]
open(LOG_MD, "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
log(f"REPORT written -> {LOG_MD}")
