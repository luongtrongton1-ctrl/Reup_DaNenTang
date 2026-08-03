@echo off
setlocal EnableExtensions

set "PROJECT_DIR=%~dp0"
set "DIST_DIR=%PROJECT_DIR%dist"

if defined PYTHON_BIN (
  set "PYTHON_CMD=%PYTHON_BIN%"
) else (
  where py >nul 2>nul
  if errorlevel 1 (
    set "PYTHON_CMD=python"
  ) else (
    set "PYTHON_CMD=py -3"
  )
)

if not "%SKIP_INSTALL%"=="1" (
  call %PYTHON_CMD% -m pip install -r "%PROJECT_DIR%requirements.txt" -r "%PROJECT_DIR%requirements-build.txt"
  if errorlevel 1 goto :error
)

call %PYTHON_CMD% -c "import webview, yt_dlp, faster_whisper, edge_tts, imageio_ffmpeg"
if errorlevel 1 goto :error

if not exist "%DIST_DIR%" mkdir "%DIST_DIR%"

echo Building Tonne Studio for Windows...
call %PYTHON_CMD% -m nuitka ^
  --mode=app-dist ^
  --enable-plugin=pywebview ^
  --include-package=api ^
  --include-package=services ^
  --include-package-data=webview ^
  --include-data-dir="%PROJECT_DIR%web=web" ^
  --output-dir="%DIST_DIR%" ^
  --output-folder-name=TonneStudio ^
  --output-filename=TonneStudio.exe ^
  --remove-output ^
  --assume-yes-for-downloads ^
  --nofollow-import-to=yt_dlp.extractor ^
  --noinclude-pytest-mode=nofollow ^
  --noinclude-setuptools-mode=nofollow ^
  --windows-console-mode=disable ^
  --product-name="Tonne Studio" ^
  --company-name="Tonne Studio" ^
  --file-description="Multi-platform video downloader and AI dubbing studio" ^
  --file-version=1.0.0.0 ^
  --product-version=1.0.0.0 ^
  --report="%DIST_DIR%\nuitka-report-windows.xml" ^
  "%PROJECT_DIR%main.py"
if errorlevel 1 goto :error

if not exist "%DIST_DIR%\TonneStudio.dist\TonneStudio.exe" (
  echo ERROR: Nuitka finished but the expected Windows binary is missing.
  exit /b 1
)
if not exist "%DIST_DIR%\TonneStudio.dist\web\index.html" (
  echo ERROR: Frontend assets were not bundled.
  exit /b 1
)

echo Build complete: %DIST_DIR%\TonneStudio.dist
exit /b 0

:error
echo Build failed. Review the first Nuitka or compiler error above.
exit /b 1
