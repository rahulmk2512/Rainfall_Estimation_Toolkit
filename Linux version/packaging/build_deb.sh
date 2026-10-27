#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PACKAGE_NAME="rainfall-estimation-toolkit"
APP_NAME="Rainfall Estimation Toolkit"
VERSION="${VERSION:-1.0.0}"
ARCHITECTURE="${ARCHITECTURE:-all}"
BUILD_ROOT="${PROJECT_ROOT}/build/deb"
STAGE_ROOT="${BUILD_ROOT}/${PACKAGE_NAME}"
INSTALL_ROOT="/opt/${PACKAGE_NAME}"
OUTPUT_DIR="${PROJECT_ROOT}/dist"
OUTPUT_FILE="${OUTPUT_DIR}/${PACKAGE_NAME}_${VERSION}_${ARCHITECTURE}.deb"
VENDOR_ROOT="${STAGE_ROOT}${INSTALL_ROOT}/vendor"
PYTHON_BIN="${PYTHON_BIN:-python3}"
BUNDLE_REQUIREMENTS="${BUNDLE_REQUIREMENTS:-1}"
WHEELHOUSE_DIR="${WHEELHOUSE_DIR:-}"

for notice in LICENSE THIRD_PARTY_NOTICES.md licenses/ARM-PyART-LICENSE.txt licenses/PYIWR-LICENSE.txt pyiwr/LICENSE; do
    if [[ ! -f "${PROJECT_ROOT}/${notice}" ]]; then
        printf 'Required license file missing: %s\n' "$notice" >&2
        exit 1
    fi
done

rm -rf "${STAGE_ROOT}"
mkdir -p \
    "${STAGE_ROOT}/DEBIAN" \
    "${STAGE_ROOT}${INSTALL_ROOT}" \
    "${STAGE_ROOT}/usr/bin" \
    "${STAGE_ROOT}/usr/share/pixmaps" \
    "${STAGE_ROOT}/usr/share/applications"

cat > "${STAGE_ROOT}/DEBIAN/control" <<EOF
Package: ${PACKAGE_NAME}
Version: ${VERSION}
Section: science
Priority: optional
Architecture: ${ARCHITECTURE}
Maintainer: Rahul and Binoy
Depends: python3
Recommends: libglib2.0-0, libgl1, libnss3, libxcomposite1, libxdamage1, libxrandr2, libxkbcommon-x11-0, libasound2, libatk-bridge2.0-0, libgtk-3-0
Description: Rainfall estimation and radar grid visualization toolkit
 GUI application for radar gridding, CAPPI/PPI generation, rainfall conversion,
 GeoTIFF export, and cross-section visualization on an OSM basemap.
EOF

cat > "${STAGE_ROOT}/usr/bin/${PACKAGE_NAME}" <<EOF
#!/bin/sh
APP_ROOT="${INSTALL_ROOT}"
export MPLCONFIGDIR="\${XDG_CACHE_HOME:-/tmp}/ret-mplconfig"
if [ -d "\${APP_ROOT}/vendor" ]; then
    if [ -n "\${PYTHONPATH:-}" ]; then
        export PYTHONPATH="\${APP_ROOT}/vendor:\${APP_ROOT}:\${PYTHONPATH}"
    else
        export PYTHONPATH="\${APP_ROOT}/vendor:\${APP_ROOT}"
    fi
else
    if [ -n "\${PYTHONPATH:-}" ]; then
        export PYTHONPATH="\${APP_ROOT}:\${PYTHONPATH}"
    else
        export PYTHONPATH="\${APP_ROOT}"
    fi
fi
exec python3 "\${APP_ROOT}/main.py" "\$@"
EOF

cat > "${STAGE_ROOT}/usr/share/applications/${PACKAGE_NAME}.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=${APP_NAME}
Comment=Radar rainfall estimation and grid visualization toolkit
Exec=${PACKAGE_NAME}
Icon=${PACKAGE_NAME}
Terminal=false
Categories=Science;Education;
StartupNotify=true
EOF

chmod 0755 "${STAGE_ROOT}/usr/bin/${PACKAGE_NAME}"

cp -r \
    "${PROJECT_ROOT}/core" \
    "${PROJECT_ROOT}/ui" \
    "${PROJECT_ROOT}/map" \
    "${PROJECT_ROOT}/pyiwr" \
    "${PROJECT_ROOT}/licenses" \
    "${STAGE_ROOT}${INSTALL_ROOT}/"

cp \
    "${PROJECT_ROOT}/main.py" \
    "${PROJECT_ROOT}/icon.ico" \
    "${PROJECT_ROOT}/requirements.txt" \
    "${PROJECT_ROOT}/LICENSE" \
    "${PROJECT_ROOT}/THIRD_PARTY_NOTICES.md" \
    "${STAGE_ROOT}${INSTALL_ROOT}/"

install -m 0644 "${PROJECT_ROOT}/icon.png" \
    "${STAGE_ROOT}/usr/share/pixmaps/${PACKAGE_NAME}.png"

if [ "${BUNDLE_REQUIREMENTS}" = "1" ]; then
    mkdir -p "${VENDOR_ROOT}"
    PIP_ARGS=(
        -m
        pip
        install
        --disable-pip-version-check
        --no-compile
        --target
        "${VENDOR_ROOT}"
        -r
        "${PROJECT_ROOT}/requirements.txt"
    )

    if [ -n "${WHEELHOUSE_DIR}" ]; then
        PIP_ARGS+=(
            --no-index
            --find-links
            "${WHEELHOUSE_DIR}"
        )
    fi

    "${PYTHON_BIN}" "${PIP_ARGS[@]}"
fi

find "${STAGE_ROOT}${INSTALL_ROOT}" -type d -name "__pycache__" -prune -exec rm -rf {} +
find "${STAGE_ROOT}${INSTALL_ROOT}" -type f -name "*.pyc" -delete

mkdir -p "${OUTPUT_DIR}"
dpkg-deb --build "${STAGE_ROOT}" "${OUTPUT_FILE}"

printf 'Built package: %s\n' "${OUTPUT_FILE}"
