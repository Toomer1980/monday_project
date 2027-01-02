from __future__ import annotations

import hashlib
import html
import json
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
from PIL import ExifTags, Image

ROOT        = Path(r"C:\Users\toome\Desktop\SovereignCore\Talent_Launch_2026")
LIVE_DIR    = ROOT / "02_LIVE_CAMERA_HEADSHOTS"
CC_DIR      = ROOT / "03_CENTRAL_CASTING_PHOTOS"
DISC_DIR    = ROOT / "09_THOMAS_VERIFIED_DISCOVERY"
CLOUD_CACHE = DISC_DIR / "Hotmail_OneDrive_Pull"
REPORT_JS   = ROOT / "08_LOGS_TELEMETRY" / "FaceID_Scour_Report.json"
GALLERY     = DISC_DIR / "Thomas_Verified_Gallery.html"

HOME = Path.home()
SCAN_ROOTS = [
    HOME / "OneDrive" / "Pictures",
    HOME / "Pictures",
    HOME / "Downloads",
    HOME / "Desktop",
    HOME / "OneDrive" / "Desktop",
    HOME / "Documents",
    CLOUD_CACHE,
]
SKIP_DIRS = {
    "sovereigncore", "r_and_d_recovered", "github_portfolio", "localai_core",
    "content_vault_52weeks", "content_vault_4d_full", "content_vault_4d_shorts",
    "node_modules", ".git", "backups", "appdata", "__pycache__", "venv", ".venv",
}
SKIP_FILES = (
    "screenshot", "screen shot", "capture", "image_2", "image_3", "image_01feb9",
    "1797740508058", "watermarked_img", "lookbook", "gemini", "snip", "thumb",
    "icon", "logo", "banner", "receipt", "lowes", "invoice", "cdx-", "week_",
    "oracle_4k", "shader", "tarot", "codex", "printify", "tiktok",
)
IMG_EXTS = {".jpg", ".jpeg", ".png"}


def ensure_torchvision_shim() -> str:
    """Uses native torchvision if ABI matches, else installs full pure-PyTorch/PIL shim."""
    try:
        import torchvision  # noqa: F401
        from torchvision.ops.boxes import batched_nms  # noqa: F401
        from torchvision.transforms import functional as _f  # noqa: F401
        return "native_torchvision"
    except Exception:
        import torch

        def _nms(boxes, scores, iou_threshold):
            if boxes.numel() == 0:
                return torch.empty((0,), dtype=torch.int64, device=boxes.device)
            x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
            areas = (x2 - x1).clamp(min=0) * (y2 - y1).clamp(min=0)
            order = scores.argsort(descending=True)
            keep = []
            while order.numel() > 0:
                i = int(order[0].item())
                keep.append(i)
                if order.numel() == 1:
                    break
                rest = order[1:]
                xx1 = torch.maximum(x1[i], x1[rest])
                yy1 = torch.maximum(y1[i], y1[rest])
                xx2 = torch.minimum(x2[i], x2[rest])
                yy2 = torch.minimum(y2[i], y2[rest])
                inter = (xx2 - xx1).clamp(min=0) * (yy2 - yy1).clamp(min=0)
                union = areas[i] + areas[rest] - inter
                iou = inter / union.clamp(min=1e-6)
                order = rest[iou <= iou_threshold]
            return torch.tensor(keep, dtype=torch.int64, device=boxes.device)

        def _batched_nms(boxes, scores, idxs, iou_threshold):
            if boxes.numel() == 0:
                return torch.empty((0,), dtype=torch.int64, device=boxes.device)
            max_coord = boxes.max()
            offsets = idxs.to(boxes) * (max_coord + 1)
            return _nms(boxes + offsets[:, None], scores, iou_threshold)

        def _to_tensor(pic):
            if isinstance(pic, torch.Tensor):
                return pic.float() / 255.0 if pic.dtype == torch.uint8 else pic
            arr = np.array(pic, copy=True)
            if arr.ndim == 2:
                arr = arr[:, :, None]
            t = torch.from_numpy(arr).permute(2, 0, 1).contiguous()
            return t.float().div(255.0) if t.dtype == torch.uint8 else t.float()

        def _resize(img, size, interpolation=None):
            if isinstance(size, int):
                w, h = img.size
                if w <= h:
                    nw, nh = size, int(size * h / w)
                else:
                    nh, nw = size, int(size * w / h)
            else:
                nh, nw = size[0], size[1]
            return img.resize((nw, nh), Image.BILINEAR)

        def _crop(img, top, left, height, width):
            return img.crop((left, top, left + width, top + height))

        def _normalize(tensor, mean, std, inplace=False):
            if not inplace:
                tensor = tensor.clone()
            m = torch.as_tensor(mean, dtype=tensor.dtype, device=tensor.device).view(-1, 1, 1)
            s = torch.as_tensor(std, dtype=tensor.dtype, device=tensor.device).view(-1, 1, 1)
            return tensor.sub_(m).div_(s)

        for mod_name in list(sys.modules.keys()):
            if mod_name == "torchvision" or mod_name.startswith("torchvision."):
                del sys.modules[mod_name]

        tv = types.ModuleType("torchvision")
        tv.__path__ = []
        tv_ops = types.ModuleType("torchvision.ops")
        tv_ops.__path__ = []
        tv_boxes = types.ModuleType("torchvision.ops.boxes")
        tv_boxes.nms = _nms
        tv_boxes.batched_nms = _batched_nms
        tv_ops.nms = _nms
        tv_ops.batched_nms = _batched_nms
        tv_ops.boxes = tv_boxes

        tv_tr = types.ModuleType("torchvision.transforms")
        tv_tr.__path__ = []
        tv_fn = types.ModuleType("torchvision.transforms.functional")
        tv_fn.to_tensor = _to_tensor
        tv_fn.resize = _resize
        tv_fn.crop = _crop
        tv_fn.normalize = _normalize
        tv_tr.functional = tv_fn
        tv_tr.ToTensor = lambda: _to_tensor

        tv.ops = tv_ops
        tv.transforms = tv_tr

        sys.modules["torchvision"] = tv
        sys.modules["torchvision.ops"] = tv_ops
        sys.modules["torchvision.ops.boxes"] = tv_boxes
        sys.modules["torchvision.transforms"] = tv_tr
        sys.modules["torchvision.transforms.functional"] = tv_fn
        return "pure_torch_full_shim"


def sha16(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(65536), b""):
            h.update(blk)
    return h.hexdigest()[:16]


def load_face_models():
    backend = ensure_torchvision_shim()
    print(f"[FACE-ID] Backend active: {backend}", flush=True)
    print("[FACE-ID] Loading MTCNN + VGGFace2 weights (first run caches ~107 MB once)...", flush=True)
    try:
        import torch
        from facenet_pytorch import InceptionResnetV1, MTCNN

        mtcnn = MTCNN(image_size=160, margin=18, keep_all=True, min_face_size=40, device="cpu")
        resnet = InceptionResnetV1(pretrained="vggface2").eval().to("cpu")
        print("[FACE-ID] Models ready on CPU (RTX 2050 VRAM untouched).", flush=True)
        return torch, mtcnn, resnet, backend
    except Exception as exc:
        print(f"[WARN] FaceNet load error: {exc}", flush=True)
        return None, None, None, backend


def get_embeddings(path: Path, torch, mtcnn, resnet):
    try:
        with Image.open(path) as im:
            w, h = im.size
            exif = im.getexif()
            cam = ""
            if exif:
                tags = {ExifTags.TAGS.get(k, k): v for k, v in exif.items()}
                cam = f"{tags.get('Make', '')} {tags.get('Model', '')}".strip()
            rgb = im.convert("RGB")
            scale = min(1.0, 900.0 / float(max(w, h)))
            rgb_s = rgb.resize((max(64, int(w * scale)), max(64, int(h * scale)))) if scale < 1.0 else rgb
    except Exception:
        return None

    try:
        boxes, probs = mtcnn.detect(rgb_s)
        if boxes is None or len(boxes) == 0:
            return None
        faces = mtcnn(rgb_s)
        if faces is None:
            return None
        if faces.ndim == 3:
            faces = faces.unsqueeze(0)
        with torch.no_grad():
            embs = resnet(faces).cpu().numpy()
        embs = embs / np.clip(np.linalg.norm(embs, axis=1, keepdims=True), 1e-8, None)

        gray = np.asarray(rgb_s.convert("L"), dtype=np.float32)
        sharp = float(np.diff(gray, axis=1).var() + np.diff(gray, axis=0).var())
        bright = float(gray.mean())
        return {
            "w": w, "h": h, "cam": cam, "boxes": boxes, "probs": probs,
            "embs": embs, "sharp": round(sharp, 1), "bright": round(bright, 1),
            "sw": rgb_s.size[0], "sh": rgb_s.size[1],
        }
    except Exception:
        return None


def list_rclone_remotes() -> list[str]:
    rc = shutil.which("rclone")
    if not rc:
        return []
    try:
        out = subprocess.check_output([rc, "listremotes"], text=True, timeout=10)
        return [ln.strip() for ln in out.splitlines() if ln.strip()]
    except Exception:
        return []


def main():
    DISC_DIR.mkdir(parents=True, exist_ok=True)
    CLOUD_CACHE.mkdir(parents=True, exist_ok=True)
    remotes = list_rclone_remotes()

    rc = shutil.which("rclone")
    if rc and "hotmail_onedrive:" in remotes:
        print("[CLOUD] Pulling camera photos from hotmail_onedrive:Pictures -> local cache...", flush=True)
        subprocess.run(
            [rc, "copy", "hotmail_onedrive:Pictures", str(CLOUD_CACHE),
             "--include", "*.jpg", "--include", "*.jpeg", "--include", "*.png",
             "--max-size", "15M", "--max-age", "730d", "--transfers", "3"],
            timeout=180,
        )

    torch, mtcnn, resnet, backend = load_face_models()
    if mtcnn is None:
        REPORT_JS.write_text(json.dumps({"status": "facenet_error", "backend": backend, "rclone_remotes": remotes}, indent=2), encoding="utf-8")
        return

    ref_files = sorted([p for p in LIVE_DIR.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS])
    ref_embs = []
    for rf in ref_files:
        res = get_embeddings(rf, torch, mtcnn, resnet)
        if res and len(res["embs"]) > 0:
            ref_embs.append(res["embs"][0])
    if not ref_embs:
        print("[WARN] No verified reference face found in 02_LIVE_CAMERA_HEADSHOTS.", flush=True)
        return

    anchor = np.mean(np.stack(ref_embs, axis=0), axis=0)
    anchor = anchor / np.linalg.norm(anchor)
    print(f"[ANCHOR] Locked Thomas Toomer Face-ID signature from {len(ref_embs)} verified headshot(s).", flush=True)

    seen = {sha16(p) for p in ref_files}
    matches = []
    scanned = 0

    for base in SCAN_ROOTS:
        if not base.exists():
            continue
        is_cache = (base.resolve() == CLOUD_CACHE.resolve())
        for root_str, dirs, files in os.walk(base):
            rp = Path(root_str)
            if not is_cache and any(part.lower() in SKIP_DIRS for part in rp.parts):
                dirs[:] = []
                continue
            if len(rp.relative_to(base).parts) >= 3:
                dirs[:] = []

            for fn in files:
                p = rp / fn
                ext = p.suffix.lower()
                fn_l = fn.lower()
                if ext not in IMG_EXTS or any(sk in fn_l for sk in SKIP_FILES):
                    continue
                try:
                    st = p.stat()
                    if getattr(st, "st_file_attributes", 0) & (0x1000 | 0x40000 | 0x400000):
                        continue
                    if st.st_size < 40_000:
                        continue
                except OSError:
                    continue

                scanned += 1
                if scanned % 25 == 0:
                    print(f"  [SCAN] Checked {scanned} images | Verified Thomas matches: {len(matches)}...", flush=True)

                res = get_embeddings(p, torch, mtcnn, resnet)
                if not res:
                    continue

                sims = res["embs"] @ anchor
                best_idx = int(np.argmax(sims))
                best_sim = float(sims[best_idx])
                if best_sim < 0.62 or len(res["embs"]) > 2:
                    continue

                h16 = sha16(p)
                if h16 in seen:
                    continue
                seen.add(h16)

                box = res["boxes"][best_idx]
                face_area = max(1.0, (box[2] - box[0]) * (box[3] - box[1]))
                face_ratio = face_area / float(res["sw"] * res["sh"])
                is_solo = (len(res["embs"]) == 1)
                is_full_body = is_solo and (face_ratio <= 0.085) and (res["h"] > res["w"])

                rank_score = (
                    (best_sim * 100.0)
                    + (22.0 if is_solo else -15.0)
                    + (15.0 if res["cam"] else 0.0)
                    + min(res["sharp"] / 25.0, 20.0)
                    + min(min(res["w"], res["h"]) / 120.0, 15.0)
                    + (10.0 if 75 <= res["bright"] <= 205 else 0.0)
                )

                matches.append({
                    "path": str(p), "name": p.name, "sha": h16,
                    "similarity": round(best_sim, 3), "faces": len(res["embs"]),
                    "w": res["w"], "h": res["h"], "cam": res["cam"],
                    "face_ratio": round(face_ratio, 4),
                    "is_full_body": is_full_body, "score": round(rank_score, 2),
                })

    matches.sort(key=lambda x: x["score"], reverse=True)

    full_body_added = None
    cards = []
    for idx, m in enumerate(matches[:15], start=1):
        tag = "FULLBODY" if m["is_full_body"] else "PORTRAIT"
        dest = DISC_DIR / f"Thomas_Match_{idx:02d}_{tag}_{m['name']}"
        if not dest.exists():
            shutil.copy2(m["path"], dest)
        if m["is_full_body"] and full_body_added is None:
            cc_fb = CC_DIR / f"Thomas_Toomer_CC_FullBody_{m['name']}"
            if not cc_fb.exists():
                shutil.copy2(m["path"], cc_fb)
                full_body_added = str(cc_fb)
        uri = dest.resolve().as_uri()
        cards.append(
            f"<div style='display:inline-block;margin:10px;padding:10px;background:#161b22;border:1px solid #30363d;border-radius:10px;width:220px;vertical-align:top;'>"
            f"<img src='{uri}' style='width:200px;height:240px;object-fit:cover;border-radius:8px;'>"
            f"<div style='margin-top:6px;font-size:12px;color:#3fb950;'>Face Match: {m['similarity']} | {tag}</div>"
            f"<div style='font-size:11px;color:#8b949e;word-break:break-all;'>{html.escape(m['name'])} ({m['w']}x{m['h']})</div>"
            f"<div style='font-size:10px;color:#58a6ff;margin-top:4px;'>{html.escape(m['cam'] or 'No EXIF')}</div></div>"
        )

    gal_html = (
        "<!doctype html><html><head><meta charset='utf-8'><title>Thomas Toomer Face-ID Verified Gallery</title></head>"
        "<body style='background:#0d1117;color:#e6edf3;font-family:Segoe UI,sans-serif;padding:24px;'>"
        f"<h1>Face-ID Verified Photos of Thomas Toomer II ({len(matches)} matches out of {scanned} scanned)</h1>"
        "<p style='color:#8b949e;'>Family and non-matching faces were automatically rejected (FaceNet cosine similarity >= 0.62).</p>"
        + ("".join(cards) if cards else "<p>No additional local photos matched above 0.62; your 3 verified Drive headshots remain locked in 02_LIVE_CAMERA_HEADSHOTS.</p>")
        + "</body></html>"
    )
    GALLERY.write_text(gal_html, encoding="utf-8")

    report = {
        "backend": backend,
        "rclone_remotes_detected": remotes,
        "local_images_scanned": scanned,
        "thomas_face_matches_found": len(matches),
        "central_casting_full_body_added": full_body_added,
        "gallery_html": str(GALLERY),
        "top_matches": matches[:10],
    }
    REPORT_JS.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()