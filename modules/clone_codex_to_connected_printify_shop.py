import json
import os
import sys
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
MAP_FP = os.path.join(ROOT, "data", "printify_sku_map.json")
ALIGNED_FP = os.path.join(ROOT, "data", "printify_variant_skus_aligned.json")
SOURCE_SHOP_ID = "30053223"
SIZES = ("2XL", "XL", "S", "M", "L")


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


def detect_parent_sku(title):
    up = str(title or "").upper()
    for i in range(1, 7):
        tag = f"CDX-00{i}"
        if tag in up or f"00{i}" in up:
            return tag
    return ""


def detect_size(v):
    title = str((v or {}).get("title") or "").upper()
    opts = [str(o).upper() for o in ((v or {}).get("options") or [])]
    tokens = title.replace("/", " ").replace("|", " ").replace("-", " ").split() + opts
    for sz in SIZES:
        if sz in tokens or title.endswith(" " + sz):
            return sz
    return ""


def list_shop_products(shop_id, hdrs):
    prods = []
    for page in range(1, 10):
        r = requests.get(
            f"https://api.printify.com/v1/shops/{shop_id}/products.json",
            params={"limit": 10, "page": page},
            headers=hdrs,
            timeout=20,
        )
        if r.status_code != 200:
            break
        payload = r.json()
        chunk = payload.get("data") if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
        if not chunk:
            break
        prods.extend(chunk)
        if len(chunk) < 10:
            break
    return prods


def publish_product(shop_id, pid, hdrs):
    pub_body = {
        "title": True,
        "description": True,
        "images": True,
        "variants": True,
        "tags": True,
        "keyFeatures": True,
        "shipping_template": True,
    }
    pr = requests.post(
        f"https://api.printify.com/v1/shops/{shop_id}/products/{pid}/publish.json",
        headers={**hdrs, "Content-Type": "application/json"},
        json=pub_body,
        timeout=25,
    )
    return pr.status_code in (200, 201), pr.status_code, pr.text[:120]


def main():
    print("=" * 78)
    print(" [1/4] PRINTIFY CONNECTED SHOP SYNC & CDX-001..006 API CLONER")
    print("=" * 78)

    tok = load_env("PRINTIFY_API_TOKEN")
    cur_env_shop = load_env("PRINTIFY_SHOP_ID", SOURCE_SHOP_ID)
    if not tok:
        print("  [ABORT] PRINTIFY_API_TOKEN missing in .env")
        return

    hdrs = {"Authorization": f"Bearer {tok}", "User-Agent": "OracleSystems-SovereignCore/1.0"}
    r = requests.get("https://api.printify.com/v1/shops.json", headers=hdrs, timeout=20)
    if r.status_code != 200:
        print(f"  [FAIL] /shops.json HTTP {r.status_code}: {r.text[:140]}")
        return

    shops = r.json() if isinstance(r.json(), list) else []
    connected = []
    for sh in shops:
        sid = str(sh.get("id"))
        ch = str(sh.get("sales_channel") or "")
        print(f"  [SHOP] ID={sid:<10} | Title={str(sh.get('title') or ''):<24} | sales_channel={ch}")
        if ch and ch.lower() != "disconnected":
            connected.append(sh)

    if not connected:
        print("\n  [PENDING] All Printify stores are still 'disconnected'.")
        print("            Connect TikTok Shop (or Shopify f5rmkt-y1) inside Printify -> Manage my stores -> Connect,")
        print("            then re-run: python modules\\clone_codex_to_connected_printify_shop.py")
        return

    # Prioritize TikTok Shop if connected; otherwise use first connected store (e.g. Shopify)
    connected.sort(key=lambda s: (0 if "tiktok" in str(s.get("sales_channel", "")).lower() else 1))
    target = connected[0]
    target_id = str(target["id"])
    target_ch = str(target.get("sales_channel") or "")

    if target_id != cur_env_shop:
        update_env_key("PRINTIFY_SHOP_ID", target_id)
        print(f"\n  [UPDATED .env] PRINTIFY_SHOP_ID: {cur_env_shop} -> {target_id} ({target_ch})")
    else:
        print(f"\n  [TARGET LOCKED] Shop ID={target_id} ({target_ch})")

    # Inspect target shop products
    target_prods = list_shop_products(target_id, hdrs)
    target_by_sku = {}
    for p in target_prods:
        sku = detect_parent_sku(p.get("title", ""))
        if sku:
            target_by_sku[sku] = p

    # If target is a new shop (different from 30053223), clone any missing CDX-001..CDX-006 from 30053223
    cloned_cnt = 0
    published_cnt = 0
    if target_id != SOURCE_SHOP_ID and len(target_by_sku) < 6:
        src_prods = list_shop_products(SOURCE_SHOP_ID, hdrs)
        print(f"  [SOURCE 30053223] Found {len(src_prods)} product(s) to check for cloning into Shop {target_id}...")
        for sp in src_prods:
            sku = detect_parent_sku(sp.get("title", ""))
            if not sku or sku in target_by_sku:
                continue
            # Fetch full product definition from source shop
            full_r = requests.get(f"https://api.printify.com/v1/shops/{SOURCE_SHOP_ID}/products/{sp['id']}.json", headers=hdrs, timeout=20)
            if full_r.status_code != 200:
                print(f"  [WARN] Could not fetch source {sku} ({sp['id']}): HTTP {full_r.status_code}")
                continue
            full = full_r.json()

            clean_variants = []
            for v in (full.get("variants") or []):
                if not v.get("is_enabled"):
                    continue
                sz = detect_size(v)
                clean_variants.append({
                    "id": v["id"],
                    "price": int(v["price"]),
                    "is_enabled": True,
                    "sku": f"{sku}-{sz}" if sz else str(v.get("sku") or f"{sku}-{v['id']}"),
                })

            enabled_ids = [v["id"] for v in clean_variants]
            clean_areas = []
            for pa in (full.get("print_areas") or []):
                pa_vids = [vid for vid in (pa.get("variant_ids") or []) if vid in enabled_ids]
                if not pa_vids:
                    pa_vids = enabled_ids
                phs = []
                for ph in (pa.get("placeholders") or []):
                    imgs = []
                    for im in (ph.get("images") or []):
                        if im.get("id"):
                            imgs.append({
                                "id": im["id"],
                                "x": float(im.get("x", 0.5)),
                                "y": float(im.get("y", 0.5)),
                                "scale": float(im.get("scale", 1.0)),
                                "angle": int(im.get("angle", 0)),
                            })
                    if imgs:
                        phs.append({"position": ph.get("position", "front"), "images": imgs})
                if phs:
                    clean_areas.append({"variant_ids": pa_vids, "placeholders": phs})

            create_payload = {
                "title": full.get("title") or f"Oracle Systems {sku}",
                "description": full.get("description") or f"Oracle Systems Fibonacci Collector Edition {sku}.",
                "blueprint_id": full["blueprint_id"],
                "print_provider_id": full["print_provider_id"],
                "variants": clean_variants,
                "print_areas": clean_areas,
            }
            cr = requests.post(
                f"https://api.printify.com/v1/shops/{target_id}/products.json",
                headers={**hdrs, "Content-Type": "application/json"},
                json=create_payload,
                timeout=30,
            )
            if cr.status_code in (200, 201):
                new_p = cr.json()
                target_by_sku[sku] = new_p
                cloned_cnt += 1
                ok_pub, pcode, ptxt = publish_product(target_id, new_p["id"], hdrs)
                if ok_pub:
                    published_cnt += 1
                print(f"  [CLONED] {sku} -> NewID={new_p['id']} ({len(clean_variants)} variants) | Publish={ok_pub} (HTTP {pcode})")
            else:
                print(f"  [ERR CLONE] {sku} HTTP {cr.status_code}: {cr.text[:160]}")
    else:
        # Target already has products (or 30053223 itself was connected); ensure all 6 are published
        for sku, p in sorted(target_by_sku.items()):
            ok_pub, pcode, _ = publish_product(target_id, p["id"], hdrs)
            if ok_pub:
                published_cnt += 1
            print(f"  [SYNCED] {sku} ({p['id']}) | Publish={ok_pub} (HTTP {pcode})")

    # Save updated local SKU maps pointing to the connected target shop
    sku_map = {}
    aligned_map = {}
    for sku, p in sorted(target_by_sku.items()):
        enabled = [v for v in (p.get("variants") or []) if v.get("is_enabled")]
        sku_map[sku] = {
            "shop_id": target_id,
            "sales_channel": target_ch,
            "product_id": p["id"],
            "title": p.get("title", ""),
            "variant_ids": [v["id"] for v in enabled],
        }
        aligned_map[sku] = {
            "shop_id": target_id,
            "printify_product_id": p["id"],
            "variants": {
                str(v.get("sku") or f"{sku}-{detect_size(v)}"): {
                    "variant_id": v["id"],
                    "title": v.get("title", ""),
                    "price_cents": v.get("price", 0),
                }
                for v in enabled
            },
        }

    if sku_map:
        with open(MAP_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(sku_map, f, indent=2)
        with open(ALIGNED_FP, "w", encoding="utf-8", newline="\n") as f:
            json.dump(aligned_map, f, indent=2)

    print("-" * 78)
    print(f" [DONE] ConnectedShop={target_id} ({target_ch}) | CodexInShop={len(target_by_sku)}/6 | Cloned={cloned_cnt} | Published={published_cnt}")
    print("=" * 78)


if __name__ == "__main__":
    main()
