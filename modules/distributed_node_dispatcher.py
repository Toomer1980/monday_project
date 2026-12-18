import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FP = os.path.join(ROOT, ".env")
OUT_FP = os.path.join(ROOT, "reports", "compute_cluster_telemetry.json")


def load_env(k, default=""):
    v = os.environ.get(k, "").strip()
    if v:
        return v
    if os.path.exists(ENV_FP):
        for ln in open(ENV_FP, encoding="utf-8-sig", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                ek, ev = ln.split("=", 1)
                if ek.strip() == k and ev.strip():
                    return ev.strip().strip('"').strip("'")
    return default


def get_free_ram_mb():
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024,0)"],
            text=True, timeout=8,
        ).strip()
        return int(float(out))
    except Exception:
        return 0


def probe_gpu():
    if not shutil.which("nvidia-smi"):
        return {"present": False}
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.free,memory.total", "--format=csv,noheader"],
            text=True, timeout=8,
        ).strip()
        return {"present": True, "info": out}
    except Exception:
        return {"present": False}


def probe_remote_node():
    host = load_env("REMOTE_NODE_HOST")
    user = load_env("REMOTE_NODE_USER", "root")
    if not host or not shutil.which("ssh"):
        return {"configured": False, "status": "Add REMOTE_NODE_HOST & REMOTE_NODE_USER to .env to offload jobs to DigitalOcean"}
    r = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", f"{user}@{host}", "nproc && free -m | awk '/Mem:/ {print $7}'"],
        capture_output=True, text=True, timeout=10,
    )
    if r.returncode == 0:
        lines = (r.stdout or "").strip().splitlines()
        return {"configured": True, "online": True, "host": host, "vcpus": lines[0] if lines else "?", "avail_ram_mb": lines[1] if len(lines) > 1 else "?"}
    return {"configured": True, "online": False, "host": host, "err": (r.stderr or "").strip()[:120]}


def main():
    ram_mb = get_free_ram_mb()
    gpu = probe_gpu()
    remote = probe_remote_node()
    safe_workers = 1 if ram_mb < 1000 else (2 if ram_mb < 2000 else 4)
    safe_ffmpeg_threads = 4 if ram_mb < 1000 else 6

    telemetry = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "local_node": {
            "free_ram_mb": ram_mb,
            "free_disk_gb": round(shutil.disk_usage("C:\\").free / (1024 ** 3), 2),
            "gpu": gpu,
            "recommended_parallel_workers": safe_workers,
            "recommended_ffmpeg_threads": safe_ffmpeg_threads,
            "render_safe_now": ram_mb >= 900,
        },
        "cloud_nodes": {
            "render_gateway": "https://sovereigncore-gateway.onrender.com",
            "digitalocean_ssh_worker": remote,
        },
    }
    os.makedirs(os.path.dirname(OUT_FP), exist_ok=True)
    with open(OUT_FP, "w", encoding="utf-8", newline="\n") as f:
        json.dump(telemetry, f, indent=2)

    print("=" * 78)
    print(" SOVEREIGNCORE // DISTRIBUTED COMPUTE & MEMORY GOVERNOR")
    print("=" * 78)
    print(f"  [LOCAL NODE]  FreeRAM={ram_mb} MB | SafeWorkers={safe_workers} | FFmpegThreads={safe_ffmpeg_threads} | GPU={gpu.get('info', 'none')}")
    print(f"  [CLOUD NODE]  DigitalOcean={remote.get('online', False)} ({remote.get('status') or remote.get('host')})")
    print(f"  [SAVED]       {OUT_FP}")
    print("=" * 78)


if __name__ == "__main__":
    main()
