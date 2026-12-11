import glob
import os
import subprocess
import sys

try:
    import openpyxl
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "openpyxl"])
    import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_FP = os.path.join(ROOT, "deliverables", "TikTok_Official_Template_READY.xlsx")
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


def split_cap(cap):
    raw = [cap * w for w in WEIGHTS]
    fl = [int(x) for x in raw]
    for idx in sorted(range(5), key=lambda i: raw[i] - fl[i], reverse=True)[: cap - sum(fl)]:
        fl[idx] += 1
    return dict(zip(SIZES, fl))


def find_official_template():
    dirs = [
        os.path.join(os.path.expanduser("~"), "Downloads"),
        os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"),
        os.path.join(os.path.expanduser("~"), "Desktop"),
        os.path.join(ROOT, "deliverables"),
    ]
    hits = []
    for d in dirs:
        for fp in glob.glob(os.path.join(d, "*.xlsx")):
            bn = os.path.basename(fp)
            if bn.startswith("~$") or "READY" in bn:
                continue
            try:
                wb = openpyxl.load_workbook(fp, read_only=True)
                if "Template" in wb.sheetnames and ("Instruction" in wb.sheetnames or "Example" in wb.sheetnames):
                    hits.append((os.path.getmtime(fp), fp))
                wb.close()
            except Exception:
                pass
    hits.sort(reverse=True)
    return hits[0][1] if hits else ""


def detect_exact_mens_tshirt_category(wb):
    # 1. Inspect every worksheet (including hidden dropdown/data sheets) for Men's Short-sleeve T-shirts
    best = ""
    for sname in wb.sheetnames:
        ws = wb[sname]
        for row in ws.iter_rows(min_row=1, max_row=min(500, ws.max_row), max_col=min(20, ws.max_column), values_only=True):
            for val in row:
                if not isinstance(val, str):
                    continue
                s = val.strip()
                low = s.lower()
                if "dress" in low or "women" in low:
                    continue
                if "short-sleeve t-shirts" in low and ("/" in s or ">" in s):
                    return s
                if ("menswear" in low or "men's tops" in low) and "t-shirt" in low and not best:
                    best = s

    # 2. Check Template data validations for inline category dropdown string
    ws_t = wb["Template"]
    for dv in (ws_t.data_validations.dataValidation if ws_t.data_validations else []):
        f1 = str(dv.formula1 or "").strip().strip('"')
        low = f1.lower()
        if "t-shirt" in low and "dress" not in low and "women" not in low and not f1.startswith("="):
            return f1.split(",")[0].strip()

    return best or "Menswear & Underwear/Men's Tops/Men's Short-sleeve T-shirts"


def main():
    print("=" * 74)
    print(" [2/3] FIXING CATEGORY IN OFFICIAL TIKTOK SHOP EXCEL TEMPLATE")
    print("=" * 74)
    tpl_fp = find_official_template()
    if not tpl_fp:
        print("  [WARN] Official multi-tab TikTok template not found in Downloads/Desktop.")
        return

    print(f"  [FOUND TEMPLATE] {tpl_fp}")
    wb = openpyxl.load_workbook(tpl_fp)
    ws = wb["Template"]

    cat_val = detect_exact_mens_tshirt_category(wb)

    hdr_row = None
    cols = {}
    for r in range(1, min(10, ws.max_row + 1)):
        vals = {c: str(ws.cell(r, c).value or "").strip().lower() for c in range(1, ws.max_column + 1)}
        if any("product name" in v for v in vals.values()):
            hdr_row = r
            for c, low in vals.items():
                if low == "category" or ("category" in low and "cat" not in cols):
                    cols["cat"] = c
                elif low == "brand" or ("brand" in low and "brand" not in cols):
                    cols["brand"] = c
                elif "product name" in low:
                    cols["title"] = c
                elif "product description" in low or "description" in low:
                    cols["desc"] = c
                elif "main product image" in low or ("product image" in low and "img" not in cols):
                    cols["img"] = c
                elif "primary variation" in low and "name" in low:
                    cols["v1n"] = c
                elif "primary variation" in low and ("value" in low or "option" in low):
                    cols["v1v"] = c
                elif "secondary variation" in low and "name" in low:
                    cols["v2n"] = c
                elif "secondary variation" in low and ("value" in low or "option" in low):
                    cols["v2v"] = c
                elif "retail price" in low or "price" in low:
                    cols.setdefault("price", c)
                elif "quantity" in low or "inventory" in low or "stock" in low:
                    cols.setdefault("qty", c)
                elif "seller sku" in low or low == "sku":
                    cols.setdefault("sku", c)
                elif "weight" in low:
                    cols.setdefault("weight", c)
                elif "length" in low:
                    cols.setdefault("len", c)
                elif "width" in low:
                    cols.setdefault("wid", c)
                elif "height" in low:
                    cols.setdefault("hgt", c)
                elif "identifier" in low and "type" in low:
                    cols.setdefault("id_type", c)
            break

    if not hdr_row:
        print("  [WARN] Could not locate 'Product name' header row inside Template sheet.")
        return

    # Skip instruction/guidance rows right below header; also remove any Women's dress example row
    start_row = hdr_row + 1
    while start_row <= min(hdr_row + 6, ws.max_row):
        row_blob = " ".join(str(ws.cell(start_row, c).value or "") for c in range(1, min(12, ws.max_column + 1))).lower()
        if any(k in row_blob for k in ("required", "optional", "max ", "enter the", "do not edit", "example")):
            start_row += 1
        else:
            break

    # Purge ALL existing data/example rows from start_row downward (removes Women's dresses row cleanly)
    if ws.max_row >= start_row:
        ws.delete_rows(start_row, ws.max_row - start_row + 1)

    row_i = start_row
    for sku, title, code, tagline, price, cap in CODEX:
        qmap = split_cap(cap)
        desc = (
            f"Oracle Systems Fibonacci Collector Edition {sku} [{code}]. {tagline} "
            f"Limited run strictly capped at {cap} units. Vintage Black Unisex Jersey Short Sleeve Tee "
            "(100% Airlume combed ring-spun cotton, retail fit). Printed and fulfilled in the USA."
        )
        img = f"https://sovereigncore-gateway.onrender.com/static/previews/{sku}.jpg"
        for sz in SIZES:
            if "cat" in cols:
                ws.cell(row_i, cols["cat"], cat_val)
            if "brand" in cols:
                ws.cell(row_i, cols["brand"], "No Brand")
            if "title" in cols:
                ws.cell(row_i, cols["title"], title)
            if "desc" in cols:
                ws.cell(row_i, cols["desc"], desc)
            if "img" in cols:
                ws.cell(row_i, cols["img"], img)
            if "v1n" in cols:
                ws.cell(row_i, cols["v1n"], "Color")
            if "v1v" in cols:
                ws.cell(row_i, cols["v1v"], "Vintage Black")
            if "v2n" in cols:
                ws.cell(row_i, cols["v2n"], "Size")
            if "v2v" in cols:
                ws.cell(row_i, cols["v2v"], sz)
            if "price" in cols:
                ws.cell(row_i, cols["price"], float(f"{price:.2f}"))
            if "qty" in cols:
                ws.cell(row_i, cols["qty"], int(qmap[sz]))
            if "sku" in cols:
                ws.cell(row_i, cols["sku"], f"{sku}-{sz}")
            if "weight" in cols:
                ws.cell(row_i, cols["weight"], 0.45)
            if "len" in cols:
                ws.cell(row_i, cols["len"], 12)
            if "wid" in cols:
                ws.cell(row_i, cols["wid"], 9)
            if "hgt" in cols:
                ws.cell(row_i, cols["hgt"], 1)
            if "id_type" in cols:
                ws.cell(row_i, cols["id_type"], "GTIN_EXEMPTION")
            row_i += 1

    wb.save(OUT_FP)
    print(f"  [PASS] Rebuilt {OUT_FP}")
    print(f"         StartRow={start_row} | RowsWritten={row_i - start_row} | Category='{cat_val}'")
    print("=" * 74)


if __name__ == "__main__":
    main()
