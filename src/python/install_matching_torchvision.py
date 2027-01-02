import re
import subprocess
import sys

def main():
    try:
        import torchvision
        from facenet_pytorch import MTCNN, InceptionResnetV1
        print(f"[OK] torchvision {torchvision.__version__} + facenet_pytorch already working.")
        return 0
    except Exception:
        pass

    try:
        import torch
        tver = torch.__version__
    except Exception as exc:
        print(f"[ERR] torch not available: {exc}")
        return 1

    m = re.match(r"^(\d+)\.(\d+)", tver)
    minor_map = {
        "2.0": "0.15.*", "2.1": "0.16.*", "2.2": "0.17.*", "2.3": "0.18.*",
        "2.4": "0.19.*", "2.5": "0.20.*", "2.6": "0.21.*", "2.7": "0.22.*",
        "2.8": "0.23.*", "2.9": "0.24.*", "2.10": "0.25.*",
    }
    key = f"{m.group(1)}.{m.group(2)}" if m else ""
    tv_spec = f"torchvision=={minor_map[key]}" if key in minor_map else "torchvision"

    cmd = [sys.executable, "-m", "pip", "install", "--quiet", "--no-deps", tv_spec]
    if "+cu" in tver:
        cu_tag = tver.split("+")[1]
        cmd += ["--extra-index-url", f"https://download.pytorch.org/whl/{cu_tag}"]
    elif "+cpu" in tver:
        cmd += ["--extra-index-url", "https://download.pytorch.org/whl/cpu"]

    print(f"[PIP] Detected torch {tver} -> installing {tv_spec} (--no-deps, no torch redownload)...")
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print("[PIP] Exact minor spec failed; falling back to latest --no-deps torchvision...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--no-deps", "torchvision"])

    try:
        import torchvision
        from facenet_pytorch import MTCNN, InceptionResnetV1
        print(f"[PASS] FaceNet + torchvision {torchvision.__version__} verified online.")
        return 0
    except Exception as exc:
        print(f"[WARN] Post-install check failed: {exc}")
        return 2

if __name__ == "__main__":
    sys.exit(main())