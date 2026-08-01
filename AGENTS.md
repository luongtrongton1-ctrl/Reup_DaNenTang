# Tonne Studio — Repository Instructions

## Scope

These instructions apply to the entire repository. More specific `AGENTS.md`
files under `api/`, `services/`, and `web/` override this file for work in
those directories.

## Project Map

- `main.py`: desktop entry point, startup preparation, and pywebview window.
- `api/bridge.py`: public Python API exposed as `window.pywebview.api`.
- `services/`: downloaders, cookie handling, transcription, translation, and
  dubbing.
- `web/`: dependency-free HTML/CSS/JavaScript single-page interface.
- `README.md`: product overview and local run instructions.
- `DESIGN.md`: authoritative UI design-system rules.

The runtime boundary is important: JavaScript calls synchronous-looking
pywebview methods, while long Python operations start daemon threads and report
progress by dispatching DOM `CustomEvent`s.

## Working Rules

- Keep changes narrow and preserve the current Python + vanilla web stack.
- Use Python 3.9-compatible syntax unless the supported version is deliberately
  raised in both code and documentation.
- Do not add a framework, build step, or new dependency when the standard
  library or existing dependencies are sufficient.
- Treat API method names, result dictionaries, event names, and event payload
  keys as cross-language contracts. Update Python and every JavaScript consumer
  together.
- Long-running downloads and AI/media work must not block the pywebview UI
  thread. Emit progress, completion, and error events consistently.
- Return serializable values across the bridge. Use the existing result shape
  where practical: `{"status": "success"|"error", ...}`.
- Use `logging`, not ad-hoc `print`, for Python diagnostics.
- Preserve user-owned files and unrelated changes.

## Sensitive and Generated Data

- Cookie files and their contents are credentials. Never print, quote, commit,
  copy into fixtures, or expose them in error messages.
- Do not edit real files under `cookies/` or root-level `cookie*` files merely
  to test code. Use temporary synthetic fixtures.
- Downloads, media outputs, Whisper models, histories, and settings are runtime
  artifacts, not source files.
- Avoid network calls in routine validation. Platform integrations are volatile
  and may require authenticated cookies; mock or isolate them when adding tests.

## Validation

There is currently no committed automated test suite. Run the smallest relevant
checks, then broaden when appropriate:

```bash
python3 -m compileall -q main.py api services
node --check web/js/app.js
```

Run `node --check` for every changed JavaScript file. For changes involving the
bridge, manually verify both sides of each API/event contract. Launch the full
app with `python3 main.py` only when GUI startup and installed media/AI
dependencies are relevant to the change.

## Documentation

- Update `README.md` when setup, supported platforms, dependencies, or user
  workflows change.
- Update `DESIGN.md` when intentionally changing the visual system.
- Keep user-facing Vietnamese natural and keep Vietnamese/English i18n entries
  aligned when changing visible copy.

