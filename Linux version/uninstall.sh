#!/usr/bin/env bash
# Remove the per-user installation created by install.sh.
set -euo pipefail

DRY_RUN=0
REMOVE_CACHE=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
        --remove-cache) REMOVE_CACHE=1 ;;
        --help)
            printf '%s\n' \
                'Usage: bash uninstall.sh [--dry-run] [--remove-cache]' \
                'Close Rainfall Estimation Toolkit before uninstalling.' \
                'Removes the current user installation, virtual environment, launcher, and icon.' \
                'Preserves generated outputs and other extra files in the application directory.' \
                '--dry-run       Preview removals without changing files.' \
                '--remove-cache  Also remove application Matplotlib cache and installer logs.' \
                'Uses the same XDG_DATA_HOME / XDG_CACHE_HOME as install.sh. Run without sudo.'
            exit 0
            ;;
        *) printf 'Unknown option: %s. Use --help.\n' "$arg" >&2; exit 2 ;;
    esac
done

if (( EUID == 0 )); then
    printf 'Run without sudo, as the desktop user who installed the app.\n' >&2
    exit 1
fi

APP_ID=rainfall-estimation-toolkit
DATA_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}"
CACHE_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}"
APP_DIR="${DATA_DIR}/${APP_ID}"
APP_CACHE="${CACHE_DIR}/${APP_ID}"

if [[ "$DATA_DIR" != /* || "$CACHE_DIR" != /* ]]; then
    printf 'XDG_DATA_HOME and XDG_CACHE_HOME must be absolute paths.\n' >&2
    exit 1
fi
# Avoid traversing a redirected application directory or deleting a source checkout.
if [[ -L "$APP_DIR" || -e "${APP_DIR}/install.sh" || -e "${APP_DIR}/.git" ]]; then
    printf 'Refusing to remove a symlink or source checkout at: %s\n' "$APP_DIR" >&2
    exit 1
fi

remove_item() {
    local path="$1"
    if [[ -e "$path" || -L "$path" ]]; then
        if (( DRY_RUN )); then
            printf 'Would remove: %s\n' "$path"
        else
            printf 'Removing: %s\n' "$path"
            rm -rf -- "$path"
        fi
    fi
}

printf 'User installation: %s\n' "$APP_DIR"
printf 'Close the application before proceeding with an actual uninstall.\n'

printf '\n[1/3] Application and private Python environment\n'
# Keep unknown top-level entries, including generated_* output folders.
for entry in core ui map pyiwr venv main.py requirements.txt icon.ico icon.png uninstall.sh; do
    remove_item "${APP_DIR}/${entry}"
done

printf '\n[2/3] Launcher and desktop integration\n'
remove_item "${HOME}/.local/bin/${APP_ID}"
remove_item "${DATA_DIR}/applications/${APP_ID}.desktop"
remove_item "${DATA_DIR}/icons/hicolor/256x256/apps/${APP_ID}.png"

printf '\n[3/3] Optional cache cleanup\n'
if (( REMOVE_CACHE )); then
    # Remove only directories created by the launcher/installer, not the whole cache base.
    if [[ -L "$APP_CACHE" ]]; then
        printf 'Skipping redirected cache directory: %s\n' "$APP_CACHE"
    else
        remove_item "${APP_CACHE}/matplotlib"
        remove_item "${APP_CACHE}/install-logs"
    fi
else
    printf 'Keeping cache and installer logs: %s\n' "$APP_CACHE"
fi

if (( DRY_RUN )); then
    printf '\nPreview complete. No files were changed.\n'
    exit 0
fi

if [[ -d "$APP_DIR" ]]; then
    if ! rmdir -- "$APP_DIR" 2>/dev/null; then
        printf 'Preserved remaining data/files in: %s\n' "$APP_DIR"
    fi
fi
if command -v update-desktop-database >/dev/null && [[ -d "${DATA_DIR}/applications" ]]; then
    update-desktop-database "${DATA_DIR}/applications" || true
fi
if command -v gtk-update-icon-cache >/dev/null && [[ -d "${DATA_DIR}/icons/hicolor" ]]; then
    gtk-update-icon-cache --force --ignore-theme-index "${DATA_DIR}/icons/hicolor" || true
fi

printf '\nUser installation removed (or already absent).\n'
printf 'Source files, preserved outputs, system packages, and older .deb installations are unchanged.\n'
