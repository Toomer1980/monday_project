import json
import os
import py_compile
import re
import shutil
import socket
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

print("=" * 74)
print(" SOVEREIGNCORE FINAL POLISH: ORDERS CMD, YT RESUME HARDENING & CLEANUP")
print("=" * 74)

# --- A. Create shared safe Stripe key resolver (never prints raw key) ---
resolver_fp = os.path.join(ROOT, "modules", "stripe_key_resolver.py")
resolver_code = '''import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve_stripe_live_key():
    candidates = ("STRIPE_SECRET_KEY", "STRIPE_LIVE_SECRET_KEY", "STRIPE_API_KEY")
    for k in candidates:
        v = os.environ.get(k, "").strip().strip('"').strip("'")
        if v.startswith(("sk_live_", "rk_live_")):
            return v, f"os.environ:{k}"

    env_files = [
        os.path.join(ROOT, ".env"),
        os.path.join(ROOT, "config", ".env.production"),
        os.path.join(ROOT, "sovereign.env"),
        r"C:\\SovereignCore_Backup\\.env",
    ]
    for fp in env_files:
        if not os.path.exists(fp):
            continue
        for ln in open(fp, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            if s.lower().startswith("export "):
                s = s[7:].strip()
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k in candidates and v.startswith(("sk_live_", "rk_live_")):
                return v, f"{os.path.basename(fp)}:{k}"

    json_files = [
        os.path.join(ROOT, ".stripe_env.json"),
        r"C:\\SovereignCore_Backup\\.stripe_env.json",
    ]
    for fp in json_files:
        if not os.path.exists(fp):
            continue
        try:
            d = json.load(open(fp, encoding="utf-8-sig"))
            for k in ("STRIPE_SECRET_KEY", "stripe_secret_key", "secret_key", "live_secret_key"):
                v = str(d.get(k) or "").strip()
                if v.startswith(("sk_live_", "rk_live_")):
                    return v, f"{os.path.basename(fp)}:{k}"
        except Exception:
            pass

    return "", "NOT_FOUND"
'''
with open(resolver_fp, "w", encoding="utf-8", newline="\n") as f:
    f.write(resolver_code)
py_compile.compile(resolver_fp, doraise=True)

# Patch live_orders_monitor.py and weekly_health_digest_443.py to use stripe_key_resolver
for rel in ("modules/live_orders_monitor.py", "modules/weekly_health_digest_443.py"):
    fp = os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        continue
    src = open(fp, encoding="utf-8-sig").read()
    if "resolve_stripe_live_key" not in src and 'sk = env.get("STRIPE_SECRET_KEY", "")' in src:
        hook = (
            '    if ROOT not in sys.path:\n'
            '        sys.path.insert(0, ROOT)\n'
            '    from modules.stripe_key_resolver import resolve_stripe_live_key\n'
            '    sk, sk_src = resolve_stripe_live_key()\n'
        )
        src = src.replace('    sk = env.get("STRIPE_SECRET_KEY", "")\n', hook, 1)
        src = src.replace('sk.startswith("sk_live_")', 'sk.startswith(("sk_live_", "rk_live_"))')
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(fp, doraise=True)
        print(f"  [OK] Upgraded Stripe key resolver in {rel}")

# --- B. Wire .\monday.ps1 orders shortcut into modules/monday_cmd.py ---
mc_fp = os.path.join(ROOT, "modules", "monday_cmd.py")
if os.path.exists(mc_fp):
    mc = open(mc_fp, encoding="utf-8-sig").read()
    if '"orders":' not in mc:
        patched = False
        for anchor in (
            '"printify": ("modules/printify_auto_fulfiller.py", []),',
            '"audit": ("modules/unattended_readiness_audit.py", []),',
        ):
            if anchor in mc:
                mc = mc.replace(anchor, anchor + '\n    "orders": ("modules/live_orders_monitor.py", []),', 1)
                patched = True
                break
        if patched:
            with open(mc_fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(mc)
            py_compile.compile(mc_fp, doraise=True)
            print("  [OK] Wired 'orders' shortcut into modules/monday_cmd.py (.\\monday.ps1 orders)")
        else:
            print("  [WARN] Could not locate command map anchor in modules/monday_cmd.py")
    else:
        print("  [OK] 'orders' command already present in modules/monday_cmd.py")

# --- C. Inspect YouTube Episode 06 (AgTOPUkW_qM) Processing Status ---
yt_tok_fp = os.path.join(ROOT, "config", "youtube_token.json")
if os.path.exists(yt_tok_fp):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        td = json.load(open(yt_tok_fp, encoding="utf-8-sig"))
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
        yt = build("youtube", "v3", credentials=creds)
        vr = yt.videos().list(part="status,processingDetails,contentDetails,snippet", id="AgTOPUkW_qM").execute()
        items = vr.get("items") or []
        if items:
            v = items[0]
            st = v.get("status") or {}
            pd = v.get("processingDetails") or {}
            cd = v.get("contentDetails") or {}
            print(
                f"  [YT EP06 CHECK] id=AgTOPUkW_qM | uploadStatus={st.get('uploadStatus')} | "
                f"privacy={st.get('privacyStatus')} | def={cd.get('definition')} | "
                f"procStatus={pd.get('processingStatus')} | failReason={st.get('failureReason') or pd.get('processingFailureReason') or 'none'}"
            )
            if pd.get("processingProgress"):
                print(f"                  progress={pd.get('processingProgress')}")
        else:
            print("  [YT EP06 CHECK] Video AgTOPUkW_qM not found on channel.")
    except Exception as ex:
        print(f"  [YT EP06 CHECK ERR] {str(ex)[:140]}")

# --- D. Harden Chunked 4K Upload Retry Logic in Weekly Vault & Channel Overhaul ---
retry_helper = (
    "\n# YT_RESUMABLE_RETRY_HELPER\n"
    "def _resumable_upload_with_retry(req, max_retries=10):\n"
    "    import socket, time\n"
    "    socket.setdefaulttimeout(180)\n"
    "    resp = None\n"
    "    retries = 0\n"
    "    while resp is None:\n"
    "        try:\n"
    "            status, resp = req.next_chunk(num_retries=5)\n"
    "            retries = 0\n"
    "            if status:\n"
    "                print(f'  Upload progress: {int(status.progress() * 100)}%')\n"
    "        except Exception as ex:\n"
    "            retries += 1\n"
    "            if retries > max_retries:\n"
    "                raise\n"
    "            wait = min(60, 5 * retries)\n"
    "            print(f'  [YT RETRY {retries}/{max_retries}] {type(ex).__name__}: waiting {wait}s before resuming chunk...')\n"
    "            time.sleep(wait)\n"
    "    return resp\n"
)

for rel in ("modules/weekly_4d_vault_autopublisher.py", "modules/youtube_channel_overhaul.py"):
    fp = os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        continue
    orig = open(fp, encoding="utf-8-sig").read()
    if "YT_RESUMABLE_RETRY_HELPER" in orig:
        print(f"  [OK] {rel} already hardened with chunked retry helper.")
        continue

    src = orig
    # Replace standard next_chunk loop with retry wrapper if present
    pat = re.compile(
        r"([ \t]*)resp\s*=\s*None\s*\n\1while\s+resp\s+is\s+None:\s*\n(?:\1[ \t]+.+\n)+?",
        re.M,
    )
    m = pat.search(src)
    if m and "next_chunk" in m.group(0):
        indent = m.group(1)
        req_m = re.search(r"(\w+)\.next_chunk\(", m.group(0))
        req_var = req_m.group(1) if req_m else "req"
        src = src[:m.start()] + f"{indent}resp = _resumable_upload_with_retry({req_var})\n" + src[m.end():]
        # Insert helper after top imports
        src = retry_helper + "\n" + src
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        try:
            py_compile.compile(fp, doraise=True)
            print(f"  [PASS] Hardened chunked 4K upload retry loop in {rel} (timeout=180s, retries=10)")
        except Exception as ex:
            with open(fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(orig)
            print(f"  [ROLLBACK] {rel} syntax check failed: {ex}")
    else:
        has_nc = "next_chunk" in orig
        has_med = "MediaFileUpload" in orig
        print(f"  [AUDIT] {rel}: next_chunk={has_nc} | MediaFileUpload={has_med} (custom layout; inspect manually if needed)")

# --- E. Safely Archive Untracked Scratch Scripts & Ignore Personal Reference HTML ---
arch_dir = r"C:\SovereignCore_Quarantine_Copies\scratch_scripts"
scratch_files = [
    "Fix-And-Verify.ps1",
    "Launch-Batch1.ps1",
    "install_phase15.py",
    "modules/save_ig_keys.py",
    "modules/save_social_keys.py",
]
archived = 0
for rel in scratch_files:
    src_f = os.path.join(ROOT, rel)
    if os.path.isfile(src_f):
        dst_f = os.path.join(arch_dir, rel)
        os.makedirs(os.path.dirname(dst_f), exist_ok=True)
        shutil.move(src_f, dst_f)
        archived += 1
print(f"  [CLEANUP] Archived {archived} untracked scratch script(s) -> {arch_dir}")

gi_fp = os.path.join(ROOT, ".gitignore")
gi_txt = open(gi_fp, encoding="utf-8-sig", errors="replace").read() if os.path.exists(gi_fp) else ""
add_rules = [
    r for r in (
        "assets/tarot_deck/Porch-Shouting Poetry.html",
        "assets/tarot_deck/Porch-Shouting Poetry_files/",
    ) if r not in gi_txt
]
if add_rules:
    with open(gi_fp, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n# Local Reference Assets\n" + "\n".join(add_rules) + "\n")
    print(f"  [GITIGNORE] Added {len(add_rules)} local reference ignore rule(s)")

print("=" * 74)
