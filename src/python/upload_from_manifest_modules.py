import argparse
import json
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description="Queue untracked vault MP4s from Untracked_Vault_Queue_Manifest.json")
    ap.add_argument("--mode", choices=["short", "full", "both"], default="both")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--live", action="store_true", help="Actually invoke auto_publish_vault_queue.py instead of dry-run")
    args = ap.parse_args()

    root = os.getcwd()
    manifest_p = os.path.join(root, "reports", "Untracked_Vault_Queue_Manifest.json")
    if not os.path.exists(manifest_p):
        print(f"[ERR] Manifest not found: {manifest_p}")
        sys.exit(1)

    data = json.load(open(manifest_p, "r", encoding="utf-8-sig", errors="ignore"))
    shorts = data.get("untracked_shorts") or []
    fulls = data.get("untracked_full") or []

    queued = []
    if args.mode in ("short", "both"):
        for fn in shorts[: args.limit]:
            fp = os.path.join(root, "Content_Vault_4D_Shorts", fn)
            if os.path.exists(fp):
                queued.append(("short", fp))
    if args.mode in ("full", "both"):
        for fn in fulls[: args.limit]:
            fp = os.path.join(root, "Content_Vault_4D_Full", fn)
            if os.path.exists(fp):
                queued.append(("full", fp))

    print(f"[MANIFEST QUEUE] mode={args.mode} | limit={args.limit} | selected={len(queued)} | live={args.live}")
    for kind, fp in queued:
        print(f"  - [{kind}] {fp}")

    if not args.live:
        print("[DRY-RUN] No uploads executed. Pass --live once YouTube OAuth token is valid.")
        return

    pub_script = os.path.join(root, "Modules", "auto_publish_vault_queue.py")
    if not os.path.exists(pub_script):
        print(f"[ERR] {pub_script} not found.")
        sys.exit(1)

    if args.mode in ("short", "both") and shorts:
        subprocess.run(
            [sys.executable, pub_script, "--mode", "short", "--count", str(min(args.limit, len(shorts)))],
            cwd=root,
            check=False,
        )
    if args.mode in ("full", "both") and fulls:
        subprocess.run(
            [sys.executable, pub_script, "--mode", "full", "--count", str(min(args.limit, len(fulls)))],
            cwd=root,
            check=False,
        )


if __name__ == "__main__":
    main()
