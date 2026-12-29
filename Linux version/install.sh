#!/usr/bin/env bash
# Run as your normal desktop user; sudo is used only for apt.
set -euo pipefail

if [[ "${1:-}" == "--help" ]]; then
    printf '%s\n' \
        'Usage: bash install.sh [--skip-system-deps]' \
        'Installs for the current user in ~/.local/share/rainfall-estimation-toolkit.' \
        'Requires internet access. Uses sudo for Debian/Ubuntu system libraries.' \
        'Use --skip-system-deps only if Python venv and Qt system libraries are installed.'
    exit 0
fi
if (( $# > 1 )) || [[ $# == 1 && "$1" != "--skip-system-deps" ]]; then
    printf 'Unknown argument. Use --help.\n' >&2
    exit 2
fi
if (( EUID == 0 )); then
    printf 'Run this script without sudo, as your desktop user. It requests sudo for apt itself.\n' >&2
    exit 1
fi

SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_ID=rainfall-estimation-toolkit
DATA_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}"
APP_DIR="${DATA_DIR}/${APP_ID}"
BIN_DIR="${HOME}/.local/bin"
PYTHON_BIN=/usr/bin/python3

for required in main.py requirements.txt icon.ico icon.png uninstall.sh core ui map pyiwr; do
    if [[ ! -e "${SOURCE_DIR}/${required}" ]]; then
        printf 'Missing source file or directory: %s\n' "${SOURCE_DIR}/${required}" >&2
        exit 1
    fi
done

INSTALL_LOG_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}/${APP_ID}/install-logs"
mkdir -p "$INSTALL_LOG_DIR"
INSTALL_LOG="$(mktemp "${INSTALL_LOG_DIR}/install-$(date +%Y%m%d-%H%M%S)-XXXXXX.log")"
exec > >(tee -a "$INSTALL_LOG") 2>&1

# Count completed stages, not elapsed time or download bytes.
show_progress() {
    local completed="$1" label="$2" filled empty
    printf -v filled '%*s' "$((completed * 4))" ''
    printf -v empty '%*s' "$((20 - completed * 4))" ''
    printf '\n[%s%s] %s/5 stages complete | %s\n' "${filled// /#}" "${empty// /-}" "$completed" "$label"
}
installation_exit() {
    local status=$?
    if (( status != 0 )); then
        printf '\nInstallation stopped (exit code %s). See the error above.\n' "$status"
    fi
    printf 'Installation log: %s\n' "$INSTALL_LOG"
}
trap installation_exit EXIT

show_progress 0 'Checking and installing system libraries'
if [[ "${1:-}" != "--skip-system-deps" ]]; then
    command -v apt-get >/dev/null || { printf 'This installer requires Debian/Ubuntu apt-get.\n' >&2; exit 1; }
    command -v sudo >/dev/null || { printf 'sudo is required to install system libraries.\n' >&2; exit 1; }
    if ! sudo apt-get update; then
        printf '%s\n' \
            'Warning: APT could not refresh all repositories (see errors above).' \
            'Trying the required packages using existing APT lists; signature checks remain enabled.' \
            'Repair the failing repository separately. If required packages are unavailable, installation will stop.' >&2
    fi
    # Newer Debian/Ubuntu releases renamed several runtime libraries with t64.
    runtime_package() {
        local candidate
        for candidate in "$@"; do
            if apt-cache policy "$candidate" | awk '/Candidate:/ { if ($2 != "(none)") found=1 } END { exit !found }'; then
                printf '%s\n' "$candidate"
                return 0
            fi
        done
        printf 'No apt candidate for %s\n' "$*" >&2
        return 1
    }
    GLIB_PACKAGE="$(runtime_package libglib2.0-0t64 libglib2.0-0)"
    ALSA_PACKAGE="$(runtime_package libasound2t64 libasound2)"
    GTK_PACKAGE="$(runtime_package libgtk-3-0t64 libgtk-3-0)"
    ATK_PACKAGE="$(runtime_package libatk-bridge2.0-0t64 libatk-bridge2.0-0)"
    if ! sudo apt-get install -y python3 python3-venv ca-certificates \
        "$GLIB_PACKAGE" "$ALSA_PACKAGE" "$GTK_PACKAGE" "$ATK_PACKAGE" \
        libgl1 libegl1 libnss3 libdbus-1-3 libxcomposite1 libxdamage1 \
        libxrandr2 libxkbcommon-x11-0 libxcb-xinerama0 libxcb-cursor0 \
        libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0; then
        printf '%s\n' \
            'System dependency installation failed. Python installation has not started.' \
            'Resolve the APT errors above, then rerun this installer.' >&2
        exit 1
    fi
fi

show_progress 1 'Preparing private Python environment'
mkdir -p "$APP_DIR" "$BIN_DIR" "${DATA_DIR}/applications" "${DATA_DIR}/icons/hicolor/256x256/apps"
"$PYTHON_BIN" -m venv "${APP_DIR}/venv"
show_progress 2 'Installing Python dependencies (pip download progress below)'
"${APP_DIR}/venv/bin/python" -m pip install --upgrade pip
"${APP_DIR}/venv/bin/python" -m pip install -r "${SOURCE_DIR}/requirements.txt"
"${APP_DIR}/venv/bin/python" -m pip check

show_progress 3 'Installing application files, icon, and launcher'

# Copy only application assets, excluding build products and Python caches.
"${APP_DIR}/venv/bin/python" - "$SOURCE_DIR" "$APP_DIR" "$BIN_DIR" "$DATA_DIR" <<'PY'
import os
from pathlib import Path
import shlex
import shutil
import sys

source, destination, bin_dir, data_dir = map(Path, sys.argv[1:])
app_id = "rainfall-estimation-toolkit"
if source.resolve() != destination.resolve():
    for name in ("core", "ui", "map", "pyiwr"):
        shutil.copytree(source / name, destination / name, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
    for name in ("main.py", "requirements.txt", "icon.ico", "icon.png", "uninstall.sh"):
        shutil.copy2(source / name, destination / name)

launcher = bin_dir / app_id
launcher.write_text(
    "#!/bin/sh\n"
    "unset PYTHONHOME PYTHONPATH\n"
    'export PYTHONNOUSERSITE=1\n'
    'export MPLCONFIGDIR="${XDG_CACHE_HOME:-$HOME/.cache}/rainfall-estimation-toolkit/matplotlib"\n'
    'mkdir -p "$MPLCONFIGDIR"\n'
    f"cd {shlex.quote(str(destination))} || exit 1\n"
    f"exec {shlex.quote(str(destination / 'venv/bin/python'))} "
    f"{shlex.quote(str(destination / 'main.py'))} \"$@\"\n"
)
launcher.chmod(0o755)
shutil.copy2(source / "icon.png", data_dir / "icons/hicolor/256x256/apps" / f"{app_id}.png")

# Desktop Exec quoting has its own escaping rules, separate from shell quoting.
exec_path = str(launcher).replace("%", "%%")
exec_path = ''.join('\\' + char if char in '\\"`$' else char for char in exec_path)
exec_path = exec_path.replace('\\', '\\\\')
(data_dir / "applications" / f"{app_id}.desktop").write_text(
    "[Desktop Entry]\nType=Application\nVersion=1.0\n"
    "Name=Rainfall Estimation Toolkit\n"
    "Comment=Radar rainfall estimation and grid visualization\n"
    f'Exec="{exec_path}"\nIcon={app_id}\n'
    "Terminal=false\nCategories=Science;Education;\nStartupNotify=true\n"
)
PY

show_progress 4 'Refreshing the application menu and icon cache'
if command -v update-desktop-database >/dev/null; then
    update-desktop-database "${DATA_DIR}/applications" || true
fi
if command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache --force --ignore-theme-index "${DATA_DIR}/icons/hicolor" || true
fi
show_progress 5 'Installation complete'
printf '\nInstalled. Open Rainfall Estimation Toolkit from the applications menu.\n'
printf 'Or run: "%s/%s"\n' "$BIN_DIR" "$APP_ID"
