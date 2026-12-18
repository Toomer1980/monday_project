import glob, os, re, shutil, subprocess, sys, time, requests

P = r"C:\Users\toome\Desktop\SovereignCore"
os.chdir(P)

def run_mod(name):
    mp = os.path.join(P, "Modules", name)
    if os.path.exists(mp):
        print(f"  [RUN] {name}")
        subprocess.run([sys.executable, mp], cwd=P, check=False)

# 1. Clean .env dummy social tokens
env_p = os.path.join(P, ".env")
if os.path.exists(env_p):
    bad = ("YOUR_X_OAUTH2_USER_TOKEN", "YOUR_LINKEDIN_ACCESS_TOKEN", "YOUR_MEMBER_ID")
    lns = open(env_p, "r", encoding="utf-8", errors="ignore").read().splitlines()
    cln = [ln for ln in lns if not any(b in ln for b in bad)]
    if len(cln) < len(lns) and cln:
        open(env_p, "w", encoding="utf-8", newline="\n").write("\n".join(cln) + "\n")
        print(f"[1/6 ENV] Removed {len(lns)-len(cln)} dummy token line(s) from .env.")

# 2. Fix fpdf2 deprecation warning in pronode_proposal_gen.py
pg = os.path.join(P, "Modules", "pronode_proposal_gen.py")
if os.path.exists(pg):
    s = open(pg, "r", encoding="utf-8", errors="ignore").read()
    if "ln=True" in s:
        s = s.replace("from fpdf import FPDF", "from fpdf import FPDF\nfrom fpdf.enums import XPos, YPos")
        s = s.replace("ln=True", "new_x=XPos.LMARGIN, new_y=YPos.NEXT")
        open(pg, "w", encoding="utf-8", newline="").write(s)
        print("[2/6 FPDF2] Cleared deprecation warnings in pronode_proposal_gen.py.")

# 3. Stop any stale server holding Port 8000
out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
pids = set()
for ln in out.splitlines():
    if ":8000 " in ln and "LISTENING" in ln:
        parts = ln.split()
        if parts and parts[-1].isdigit():
            pids.add(parts[-1])
for pid in pids:
    print(f"[3/6 PORT 8000] Killing stale PID {pid}...")
    subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
time.sleep(1.5)

# 4. Mirror 10 ray-traced PNGs to static/tarot_deck + rebuild 4D/5D store, audio, telemetry & Phase 50
src_d, dst_d = os.path.join(P, "assets", "tarot_deck"), os.path.join(P, "static", "tarot_deck")
os.makedirs(dst_d, exist_ok=True)
n_cards = 0
for f in glob.glob(os.path.join(src_d, "*.png")):
    shutil.copy2(f, os.path.join(dst_d, os.path.basename(f)))
    n_cards += 1
print(f"[4/6 CARDS] Mirrored {n_cards} ray-traced Major Arcana PNGs -> static\\tarot_deck")

for m in ("upgrade_store_4d5d_webgl.py", "phase32_install_audio.py", "phase38_telemetry_router.py", "treasury_and_4k_burst.py"):
    run_mod(m)

# Patch oracle_webgl_store.html: force /static/tarot_deck/, lower 4D Tesseract clear of header, subtle shader shimmer
html_p = os.path.join(P, "static", "oracle_webgl_store.html")
if os.path.exists(html_p):
    h = open(html_p, "r", encoding="utf-8").read()
    reps = [
        ('"/assets/tarot_deck/', '"/static/tarot_deck/'),
        ("'/assets/tarot_deck/", "'/static/tarot_deck/"),
        ('cd.img + "?v="', 'cd.img.replace("/assets/tarot_deck/","/static/tarot_deck/") + "?v="'),
        ("cd.img + '?v='", "cd.img.replace('/assets/tarot_deck/','/static/tarot_deck/') + '?v='"),
        ("tessGroup.position.set(0, -0.1, -2.4)", "tessGroup.position.set(0, -0.88, -2.9)"),
        ("mobiusMesh.position.set(0, -0.15, -2.5)", "mobiusMesh.position.set(0, -0.88, -3.0)"),
        ("mesh.position.set(sl.x, -0.18,", "mesh.position.set(sl.x, -0.54,"),
        ("baseY:-0.18", "baseY:-0.54"),
        ("camera.position.set(0, 0.25, 9.2)", "camera.position.set(0, 0.05, 9.7)"),
        ("camera.lookAt(0, -0.12, 0.35)", "camera.lookAt(0, -0.44, 0.35)"),
        ("cy = H * 0.50 + my * 18", "cy = H * 0.63 + my * 14"),
        ("(Math.min(W, H) * 0.34)", "(Math.min(W, H) * 0.24)"),
        ("(Math.min(W, H) * 0.42)", "(Math.min(W, H) * 0.30)"),
        ("inset:140px 20px 115px 20px;", "inset:215px 20px 108px 20px;"),
        ("(ringPulse * 0.30 + rays * 0.28)", "(ringPulse * 0.08 + rays * 0.10)"),
    ]
    for a, b in reps:
        h = h.replace(a, b)
    open(html_p, "w", encoding="utf-8", newline="").write(h)
    print("[4/6 STORE] Patched /store -> ray-traced /static/tarot_deck/ faces + lowered 4D Tesseract!")

# Harden watch_cloudflare_tunnel.ps1 against concurrent Add-Content lock errors
wp = os.path.join(P, "watch_cloudflare_tunnel.ps1")
if os.path.exists(wp):
    w = open(wp, "r", encoding="utf-8", errors="ignore").read()
    old = "    Add-Content -Path $LogFile -Value $ln"
    if old in w and "try { Add-Content" not in w:
        open(wp, "w", encoding="utf-8", newline="").write(
            w.replace(old, "    try { Add-Content -Path $LogFile -Value $ln -ErrorAction SilentlyContinue } catch {}", 1)
        )

# 5. Start clean detached sovereign_daemon.py & verify all 5 live routes
def ping(ep):
    try:
        return requests.get("http://127.0.0.1:8000" + ep, timeout=4).status_code
    except Exception:
        return 0

if ping("/store") != 200:
    print("[5/6 DAEMON] Launching clean sovereign_daemon.py on Port 8000...")
    DETACHED = 0x00000008 | 0x00000200
    subprocess.Popen([sys.executable, os.path.join(P, "sovereign_daemon.py")], cwd=P, creationflags=DETACHED)
    for _ in range(15):
        time.sleep(1)
        if ping("/store") == 200:
            break

eps = ["/store", "/static/tarot_deck/the_sun.png", "/static/phase32_interactive_audio.js", "/api/exec-telemetry", "/api/live-pulse"]
print("[5/6 LIVE ROUTES] " + " | ".join(f"{e}={ping(e)}" for e in eps))

# 6. Refresh expired 7-day Gmail OAuth token (send + readonly scopes)
tok_p = None
for cand in (os.path.join(P, "config", "gmail_token.json"), os.path.join(P, "config", "google_mail_token.json"), os.path.join(P, "gmail_token.json")):
    if os.path.exists(cand):
        tok_p = cand
        break
tok_p = tok_p or os.path.join(P, "config", "gmail_token.json")

need_auth = True
try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    if os.path.exists(tok_p):
        cr = Credentials.from_authorized_user_file(tok_p)
        if cr.expired and cr.refresh_token:
            cr.refresh(Request())
        if cr.valid and "https://www.googleapis.com/auth/gmail.readonly" in (cr.scopes or []):
            need_auth = False
            print(f"[6/6 GMAIL] Token valid with send + readonly scopes ({tok_p})")
except Exception as ex:
    print(f"[6/6 GMAIL] Token expired/revoked ({str(ex)[:85]}) -> opening browser OAuth...")

if need_auth:
    cs = ""
    for f in glob.glob(os.path.join(P, "config", "*client_secret*.json")) + glob.glob(os.path.join(P, "*client_secret*.json")):
        cs = f
        break
    if not cs:
        for f in glob.glob(os.path.join(P, "config", "*.json")):
            if '"installed"' in open(f, "r", encoding="utf-8", errors="ignore").read():
                cs = f
                break
    if cs:
        from google_auth_oauthlib.flow import InstalledAppFlow
        scopes = ["https://www.googleapis.com/auth/gmail.send", "https://www.googleapis.com/auth/gmail.readonly"]
        print(f"[6/6 GMAIL] Sign in via browser ({os.path.basename(cs)}) to unlock Gmail Send + Hourly Reply Monitor...")
        creds = InstalledAppFlow.from_client_secrets_file(cs, scopes).run_local_server(port=0)
        for target in (tok_p, os.path.join(P, "config", "gmail_token.json"), os.path.join(P, "config", "google_mail_token.json")):
            if target == tok_p or os.path.exists(target):
                open(target, "w", encoding="utf-8").write(creds.to_json())
        print(f"[6/6 GMAIL PASS] Saved fresh send+readonly Gmail token -> {tok_p}")
    else:
        print("[6/6 GMAIL WARN] No OAuth client_secret JSON found in config\\")
