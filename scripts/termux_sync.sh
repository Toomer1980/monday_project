#!/data/data/com.termux/files/usr/bin/bash
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"
git pull --ff-only origin main >/dev/null 2>&1 || true
python3 "$REPO_DIR/modules/termux_hud_cli.py"