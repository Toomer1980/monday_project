#!/data/data/com.termux/files/usr/bin/bash
# SovereignCore Android Termux -> GitHub Zero-USB Auto-Sync (Galaxy A35 5G / S22)
# Run directly inside Termux:
#   curl -sL https://raw.githubusercontent.com/Toomer1980/monday_project/main/mobile/android_termux/sync_android_termux.sh | bash
set -e

if ! command -v git >/dev/null 2>&1; then
    pkg update -y && pkg install -y git
fi

if [ ! -d "$HOME/storage" ] && command -v termux-setup-storage >/dev/null 2>&1; then
    echo "[INFO] Requesting Android storage permission (tap Allow if prompted)..."
    termux-setup-storage || true
    sleep 2
fi

REPO_DIR="$HOME/monday_project"
if [ ! -d "$REPO_DIR/.git" ]; then
    git clone https://github.com/Toomer1980/monday_project.git "$REPO_DIR"
fi

cd "$REPO_DIR"
git checkout main || git checkout -b main
git pull --rebase --autostash origin main || true

mkdir -p mobile/android_termux
COPIED=0
for SRC in "$HOME" "$HOME/scripts" "$HOME/storage/downloads" "$HOME/storage/shared/Download" "$HOME/storage/shared/Pydroid3" "$HOME/storage/shared/SovereignCore" "$HOME/storage/shared/Documents"; do
    if [ -d "$SRC" ]; then
        while IFS= read -r f; do
            bn=$(basename "$f")
            case "$bn" in
                *secret*|*token*|*cred*|*key*|*.env*|*password*) continue ;;
            esac
            cp -f "$f" "mobile/android_termux/$bn"
            COPIED=$((COPIED + 1))
        done < <(find "$SRC" -maxdepth 2 -not -path "$REPO_DIR/*" -not -path "*/.git/*" -type f \( -name "*.py" -o -name "*.sh" \) -size +0c 2>/dev/null)
    fi
done

git add mobile/android_termux
if ! git diff --cached --quiet; then
    git commit -m "Android Termux sync ($(date '+%Y-%m-%d %H:%M')) - $COPIED scripts"
    git push origin main
    echo "[OK] Synced Android Termux scripts to https://github.com/Toomer1980/monday_project !"
else
    echo "[OK] Android Termux scripts already up to date ($COPIED checked)."
fi
