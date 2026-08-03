#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
DIST_DIR="${PROJECT_DIR}/dist"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: build.sh only builds the macOS artifact. Use build.bat on Windows." >&2
  exit 1
fi

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "ERROR: Python command not found: ${PYTHON_BIN}" >&2
  exit 1
fi

if ! "${PYTHON_BIN}" -c '
import sys

executable = sys.executable
unsupported = (
    executable == "/usr/bin/python3"
    or executable.startswith("/Library/Developer/CommandLineTools/")
    or executable.startswith("/Applications/Xcode.app/")
)
raise SystemExit(1 if unsupported else 0)
'; then
  echo "ERROR: Apple system Python cannot create a standalone Nuitka app." >&2
  echo "Install CPython with python.org, Homebrew, or pyenv, then run:" >&2
  echo "  PYTHON_BIN=/path/to/python3 ./build.sh" >&2
  exit 1
fi

if [[ "${SKIP_INSTALL:-0}" != "1" ]]; then
  "${PYTHON_BIN}" -m pip install \
    -r "${PROJECT_DIR}/requirements.txt" \
    -r "${PROJECT_DIR}/requirements-build.txt"
fi

"${PYTHON_BIN}" -c "import webview, yt_dlp, faster_whisper, edge_tts, imageio_ffmpeg"
mkdir -p "${DIST_DIR}"

echo "Building Tonne Studio for macOS..."
"${PYTHON_BIN}" -m nuitka \
  --mode=app-dist \
  --static-libpython=no \
  --enable-plugin=pywebview \
  --include-package=api \
  --include-package=services \
  --include-package-data=webview \
  --include-data-dir="${PROJECT_DIR}/web=web" \
  --output-dir="${DIST_DIR}" \
  --output-folder-name=TonneStudio \
  --output-filename=TonneStudio \
  --remove-output \
  --assume-yes-for-downloads \
  --nofollow-import-to=yt_dlp.extractor \
  --noinclude-pytest-mode=nofollow \
  --noinclude-setuptools-mode=nofollow \
  --macos-app-name="Tonne Studio" \
  --macos-app-version=1.0.0 \
  --macos-app-mode=gui \
  --macos-prohibit-multiple-instances \
  --macos-signed-app-name=com.tonnestudio.app \
  --product-name="Tonne Studio" \
  --company-name="Tonne Studio" \
  --file-description="Multi-platform video downloader and AI dubbing studio" \
  --report="${DIST_DIR}/nuitka-report-macos.xml" \
  "${PROJECT_DIR}/main.py"

APP_PATH="${DIST_DIR}/TonneStudio.app"
if [[ ! -x "${APP_PATH}/Contents/MacOS/TonneStudio" ]]; then
  echo "ERROR: Nuitka finished but the expected app bundle is incomplete: ${APP_PATH}" >&2
  exit 1
fi

if [[ ! -f "${APP_PATH}/Contents/Resources/web/index.html" ]] \
  && [[ ! -f "${APP_PATH}/Contents/MacOS/web/index.html" ]]; then
  echo "ERROR: Frontend assets were not bundled into ${APP_PATH}" >&2
  exit 1
fi

echo "Build complete: ${APP_PATH}"
echo "Validate with: codesign --verify --deep --strict \"${APP_PATH}\""
