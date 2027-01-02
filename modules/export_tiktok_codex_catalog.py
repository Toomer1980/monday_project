import csv
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "deliverables")
os.makedirs(OUT_DIR, exist_ok=True)

CODEX = [
    ("CDX-001", "Oracle Systems CDX-001 Codex Drop 001 Unisex Jersey Short Sleeve Tee", "S.T.F.U.A.M.Y.O.F.B.", "Before observation, every symbol holds infinite states.", 28.00, 144),
    ("CDX-002", "Oracle Systems CDX-002 Codex Drop 002 Unisex Jersey Short Sleeve Tee", "W.I.T.A.F.I.W.W.P.", "Until a boundary folds flat ink across space.", 29.00, 233),
    ("CDX-003", "Oracle Systems CDX-003 Codex Drop 003 Unisex Jersey Short Sleeve Tee", "D.F.W.M.A.I.W.F.W.Y.", "Turning silent geometry into a living signal.", 31.00, 377),
    ("CDX-004", "Oracle Systems CDX-004 Codex Drop 004 Unisex Jersey Short Sleeve Tee", "T.M.C.H.B.A.F.E.", "That travels through time at the speed of recognition.", 34.00, 610),
    ("CDX-005", "Oracle Systems CDX-005 Codex Drop 005 Unisex Jersey Short Sleeve Tee", "I.J.W.T.G.T.F.H.", "Inverting surface and meaning on a single continuous edge.", 39.00, 987),
    ("CDX-006", "Oracle Systems CDX-006 Codex Drop 006 Unisex Jersey Short Sleeve Tee", "I.D.K.W.T.F.I.D.", "Where the observer creates the code and resets the loop.", 47.00, 1597),
]

SIZES = ["S", "M", "L", "XL", "2XL"]
WEIGHTS = [0.15, 0.25, 0.30, 0.20, 0.10]
HEADERS = [
    "Category", "Brand", "Product Name", "Product Description", "Main Product Image",
    "Variation Name 1", "Variation Value 1", "Variation Name 2", "Variation Value 2",
    "Seller SKU", "Price (USD)", "Quantity", "Package Weight (lb)",
    "Package Length (in)", "Package Width (in)", "Package Height (in)",
    "Identifier Code Type", "Identifier Code",
]


def split_cap(cap):
    raw = [cap * w for w in WEIGHTS]
    floored = [int(x) for x in raw]
    rem = cap - sum(floored)
    for idx in sorted(range(len(WEIGHTS)), key=lambda i: (raw[i] - floored[i]), reverse=True)[:rem]:
        floored[idx] += 1
    return dict(zip(SIZES, floored))


def main():
    rows = []
    for sku, title, code, tagline, price, cap in CODEX:
        qmap = split_cap(cap)
        desc = (
            f"Oracle Systems Fibonacci Collector Edition {sku} [{code}]. {tagline} "
            f"Limited edition run strictly capped at {cap} total units. "
            "Printed on a soft Vintage Black Unisex Jersey Short Sleeve Tee "
            "(100% Airlume combed and ring-spun cotton, retail fit, ribbed knit collar, shoulder taping). "
            "High-definition front sacred 4D diamond crest artwork printed and fulfilled in the USA."
        )
        img_url = f"https://sovereigncore-gateway.onrender.com/static/previews/{sku}.jpg"
        for sz in SIZES:
            rows.append([
                "Menswear & Underwear > Men's Tops > T-Shirts", "No Brand", title, desc, img_url,
                "Color", "Vintage Black", "Size", sz, f"{sku}-{sz}", f"{price:.2f}", qmap[sz],
                "0.45", "12", "9", "1", "GTIN_EXEMPTION", "",
            ])

    csv_fp = os.path.join(OUT_DIR, "tiktok_shop_cdx001_cdx006_bulk_import.csv")
    with open(csv_fp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        w.writerows(rows)
    print(f"[SAVED CSV]  {csv_fp} ({len(rows)} rows, {sum(r[11] for r in rows)} total units)")

    try:
        import openpyxl
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "openpyxl"])
        import openpyxl

    xlsx_fp = os.path.join(OUT_DIR, "tiktok_shop_cdx001_cdx006_bulk_import.xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "TikTok_Codex_Import"
    ws.append(HEADERS)
    for r in rows:
        ws.append(r)
    wb.save(xlsx_fp)
    print(f"[SAVED XLSX] {xlsx_fp} (Ready for TikTok Seller Center .xlsx upload)")


if __name__ == "__main__":
    main()
