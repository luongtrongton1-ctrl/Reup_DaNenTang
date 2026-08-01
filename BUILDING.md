# Building Tonne Studio with Nuitka

The project ships two native build entrypoints:

- `build.sh` builds `dist/TonneStudio.app` on macOS.
- `build.bat` builds `dist/TonneStudio.dist/TonneStudio.exe` on Windows.

Nuitka compiles Python modules to native code and places the Python runtime,
pywebview backend, frontend files, FFmpeg binary, and imported dependencies
inside the distributable artifact.

## Requirements

- CPython 3.9 or newer from python.org, Homebrew, or pyenv, matching the
  target CPU architecture. Apple's `/usr/bin/python3` and Xcode Command Line
  Tools Python cannot create a standalone Nuitka app.
- macOS: Xcode Command Line Tools (`xcode-select --install`).
- Windows: Visual Studio Build Tools with C++ support, or allow Nuitka to
  download its supported MinGW64 toolchain when prompted.
- Network access on the first build for Python packages, Nuitka build tools,
  and compiler caches.

Nuitka does not cross-compile these artifacts. Run `build.sh` on macOS and
`build.bat` on Windows. An arm64 Python creates an arm64 macOS app; use an
x86_64 or universal Python environment when that architecture is required.

## macOS

```bash
chmod +x build.sh
./build.sh
open dist/TonneStudio.app
```

If `python3` resolves to Apple's system Python, select a supported CPython:

```bash
PYTHON_BIN=/path/to/python3 ./build.sh
```

To reuse an already prepared Python environment:

```bash
SKIP_INSTALL=1 PYTHON_BIN=/path/to/python3 ./build.sh
```

The default output is ad-hoc signed by Nuitka and is suitable for local use.
Public distribution still requires a Developer ID Application certificate,
hardened-runtime signing, notarization, and stapling.

## Windows

Run from Command Prompt:

```bat
build.bat
dist\TonneStudio.dist\TonneStudio.exe
```

To select a specific Python installation:

```bat
set PYTHON_BIN=C:\Python312\python.exe
build.bat
```

Set `SKIP_INSTALL=1` to skip the dependency installation step.

## Bundled and User Data

`web/` is bundled as read-only application data. Real cookie files are
deliberately excluded from both artifacts. Packaged builds store imported
cookies in:

- macOS: `~/Library/Application Support/Tonne Studio/cookies/`
- Windows: `%APPDATA%\Tonne Studio\cookies\`

Set `TONNE_STUDIO_DATA_DIR` to override that directory for testing.

Whisper model weights are downloaded to the current user's model cache on
first use; they are not embedded because their size depends on the selected
model.

## Validation

macOS:

```bash
codesign --verify --deep --strict dist/TonneStudio.app
spctl --assess --type execute --verbose dist/TonneStudio.app
```

Windows:

```bat
dist\TonneStudio.dist\TonneStudio.exe
```

Test on a clean machine of the same OS and architecture before release.
