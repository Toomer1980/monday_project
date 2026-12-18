import glob
import json
import os
import py_compile
import subprocess
import sys
import time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

HUB_FP = os.path.join(ROOT, "modules", "revenue_streams_hub.py")
FAST_TMP = os.path.join(ROOT, "Content_Vault_52Weeks", "Week_06_Sovereign_Alignment_faststart.mp4")
YT_TOK = os.path.join(ROOT, "config", "youtube_token.json")
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.exists(PYW):
    PYW = sys.executable
D = chr(36)

print("=" * 74)
print(" FIXING $5.79 CODEX SHIPPING + SYNCING VOLUMETRIC 4K PREVIEWS & LINKS")
print("=" * 74)

# A. Remove leftover faststart temp file from WinError 32
if os.path.exists(FAST_TMP):
    try:
        os.remove(FAST_TMP)
        print("  [CLEANUP] Removed leftover Week_06_Sovereign_Alignment_faststart.mp4")
    except Exception as ex:
        print(f"  [WARN] Could not remove temp file: {ex}")

# B. Insert $5.79 shipping wrapper cleanly at top of revenue_streams_hub.py (guaranteed outside try: blocks)
orig = open(HUB_FP, encoding="utf-8-sig").read()
marker = "CODEX_BUYER_SHIPPING_579"
if marker not in orig:
    helper = (
        "\n# CODEX_BUYER_SHIPPING_579\n"
        "def _create_stripe_checkout_with_codex_shipping(stripe_mod, **kwargs):\n"
        "    meta = kwargs.get('metadata') or {}\n"
        "    sku = str(meta.get('sku') or '').upper()\n"
        "    if sku.startswith('CDX-'):\n"
        "        kwargs.setdefault('shipping_address_collection', {'allowed_countries': ['US', 'CA', 'GB', 'AU']})\n"
        "        kwargs['shipping_options'] = [{\n"
        "            'shipping_rate_data': {\n"
        "                'type': 'fixed_amount',\n"
        "                'fixed_amount': {'amount': 579, 'currency': 'usd'},\n"
        "                'display_name': 'Standard Printify US Shipping',\n"
        "                'delivery_estimate': {\n"
        "                    'minimum': {'unit': 'business_day', 'value': 3},\n"
        "                    'maximum': {'unit': 'business_day', 'value': 7},\n"
        "                },\n"
        "            }\n"
        "        }]\n"
        "    return stripe_mod.checkout.Session.create(**kwargs)\n\n"
    )
    src = orig
    # Place helper right before the first module-level 'app =' or 'def ' line
    insert_at = 0
    lines = src.splitlines(keepends=True)
    offset = 0
    for ln in lines:
        if ln.startswith(("def ", "class ", "app =")):
            insert_at = offset
            break
        offset += len(ln)

    if "stripe.checkout.Session.create(" in src:
        src = src[:insert_at] + helper + src[insert_at:]
        src = src.replace("stripe.checkout.Session.create(", "_create_stripe_checkout_with_codex_shipping(stripe, ")
        with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        try:
            py_compile.compile(HUB_FP, doraise=True)
            print("  [PASS] Patched Stripe checkout -> buyer-paid $5.79 (579 cents) on CDX-001..CDX-006")
        except Exception as ex:
            with open(HUB_FP, "w", encoding="utf-8", newline="\n") as f:
                f.write(orig)
            print(f"  [ROLLBACK] Syntax error: {ex}")
            sys.exit(1)
    else:
        print("  [WARN] stripe.checkout.Session.create( not found in modules/revenue_streams_hub.py")
else:
    print("  [OK] Buyer-paid $5.79 Codex shipping already present in modules/revenue_streams_hub.py")

# C. Rebuild static/previews/ from the brand-new volumetric 4K thumbnails
subprocess.run([sys.executable, os.path.join(ROOT, "modules", "upgrade_storefront_visuals.py")], cwd=ROOT, check=False)

# D. Update B2B templates & scripts from wireframe oyG6y1fFBy0 -> volumetric 4K GB62pokYJSs
targets = (
    glob.glob(os.path.join(ROOT, "deliverables", "autonomous_pitches", "*.txt"))
    + glob.glob(os.path.join(ROOT, "deliverables", "*.txt"))
    + [
        os.path.join(ROOT, "modules", "draft_motionvillee_reply.py"),
        os.path.join(ROOT, "modules", "import_agency_leads.py"),
    ]
)
updated_n = 0
for fp in targets:
    if not os.path.isfile(fp):
        continue
    txt = open(fp, encoding="utf-8-sig", errors="replace").read()
    if "oyG6y1fFBy0" in txt:
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(txt.replace("oyG6y1fFBy0", "GB62pokYJSs"))
        updated_n += 1
print(f"  [B2B LINKS] Updated {updated_n} file(s) -> https://youtu.be/GB62pokYJSs (Volumetric 4K Ep 06)")

# E. Privatize old wireframe Episode 06 (oyG6y1fFBy0) & check GB62pokYJSs processing status
if os.path.exists(YT_TOK):
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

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
        yt = build("youtube", "v3", credentials=c)
        yt.videos().update(part="status", body={"id": "oyG6y1fFBy0", "status": {"privacyStatus": "private"}}).execute()
        vr = yt.videos().list(part="status,contentDetails,processingDetails", id="GB62pokYJSs").execute().get("items") or []
        if vr:
            v = vr[0]
            print(f"  [YOUTUBE] Privatized old wireframe oyG6y1fFBy0 | New GB62pokYJSs: def={v['contentDetails'].get('definition')} | proc={v['processingDetails'].get('processingStatus')}")
    except Exception as ex:
        print(f"  [YT WARN] {str(ex)[:140]}")

# F. Restart Local Port 8010
kill_ps = (
    f"Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
    f"Where-Object {{ {D}_.CommandLine -match 'revenue_streams_hub\\.py' }} | "
    f"ForEach-Object {{ Stop-Process -Id {D}_.ProcessId -Force -ErrorAction SilentlyContinue }}"
)
subprocess.run(["powershell", "-NoProfile", "-Command", kill_ps], check=False)
time.sleep(1)
subprocess.Popen([PYW, HUB_FP], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
for _ in range(12):
    time.sleep(1)
    try:
        r = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=3)
        if r.status_code == 200:
            print(f"  [LOCAL 8010] Online HTTP 200 | Stripe={r.json().get('stripe_key_mode')} | SKUs={r.json().get('streams_count')}")
            break
    except Exception:
        pass
print("=" * 74)
