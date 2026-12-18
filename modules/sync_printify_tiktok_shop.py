import json
import os
import subprocess
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")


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


def update_env_key(key, new_val):
    lines = open(ENV_FP, encoding="utf-8-sig", errors="replace").read().splitlines() if os.path.exists(ENV_FP) else []
    replaced = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith(key + "="):
            lines[i] = f"{key}={new_val}"
            replaced = True
            break
    if not replaced:
        lines.append(f"{key}={new_val}")
    with open(ENV_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    print("=" * 76)
    print(" [1/3] PRINTIFY TIKTOK SHOP AUTO-SWITCHER & CDX-001..006 VARIANT SYNC")
    print("=" * 76)
    tok = load_env("PRINTIFY_API_TOKEN")
    cur_id = load_env("PRINTIFY_SHOP_ID", "30053223")
    if not tok:
        print("  [ABORT] PRINTIFY_API_TOKEN missing in .env")
        return

    hdrs = {"Authorization": f"Bearer {tok}", "User-Agent": "OracleSystems-SovereignCore/1.0"}
    r = requests.get("https://api.printify.com/v1/shops.json", headers=hdrs, timeout=20)
    if r.status_code != 200:
        print(f"  [FAIL] Printify /shops.json HTTP {r.status_code}: {r.text[:140]}")
        return

    shops = r.json() if isinstance(r.json(), list) else []
    tt_shop = None
    for sh in shops:
        sid = str(sh.get("id"))
        ch = str(sh.get("sales_channel") or "")
        print(f"  [SHOP] ID={sid:<10} | Title={str(sh.get('title') or ''):<22} | Channel={ch}")
        if "tiktok" in ch.lower():
            tt_shop = sh

    if not tt_shop:
        print("\n  [ACTION NEEDED] No connected TikTok store found in Printify yet.")
        print("                  1) In Printify (opening now), click 'Manage my stores' -> 'Connect' -> 'TikTok'.")
        print("                  2) Authorize your ORACLE SYSTEMS TikTok Shop US account.")
        print("                  3) Re-run: python modules\\sync_printify_tiktok_shop.py")
        return

    new_id = str(tt_shop["id"])
    if new_id != cur_id:
        update_env_key("PRINTIFY_SHOP_ID", new_id)
        print(f"\n  [SWITCHED .env] PRINTIFY_SHOP_ID: {cur_id} -> {new_id} ({tt_shop.get('sales_channel')})")
    else:
        print(f"\n  [PASS] .env already points to connected TikTok Shop ID={new_id}")

    # Check if CDX-001..006 exist in the TikTok Shop and align all 30 variant SKUs
    pr = requests.get(f"https://api.printify.com/v1/shops/{new_id}/products.json", params={"limit": 10}, headers=hdrs, timeout=20)
    items = (pr.json().get("data") if pr.status_code == 200 and isinstance(pr.json(), dict) else []) or []
    cdx_found = [p.get("title", "") for p in items if "CDX-" in str(p.get("title", "")).upper()]
    print(f"  [TIKTOK SHOP PRODUCTS] Total={len(items)} | CodexMatches={len(cdx_found)}/6")
    if len(cdx_found) == 0 and new_id != "30053223":
        print("  [NOTE] Your 6 Codex products are still in Shop 30053223. In Printify -> My products,")
        print("         copy/publish CDX-001..CDX-006 into your new TikTok store, then re-run this script.")
    else:
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "sync_printify_variant_skus.py")], cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
