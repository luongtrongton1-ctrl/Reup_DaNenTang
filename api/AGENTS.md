# API Bridge Instructions

## Scope

Applies to files in `api/`. Also follow the repository-level `AGENTS.md`.

## Bridge Contract

- `StudioAPI` is the sole public boundary exposed to the frontend through
  `window.pywebview.api`.
- Public methods must accept and return JSON-serializable values. Do not return
  Python objects, exceptions, `Path` instances, or thread handles.
- Keep response shapes stable. Error paths should return a useful
  `{"status": "error", "message": ...}` result or emit the matching error event.
- Before renaming a method or payload key, search all of `web/js/` and update
  every caller/listener in the same change.
- Event names form triplets where applicable:
  `<operation>-progress`, `<operation>-complete`, and `<operation>-error`.
  Include the operation's `taskId` when concurrent jobs need correlation.

## Threading and UI

- Use `_run_in_thread` for network, download, transcription, translation, and
  FFmpeg work so the desktop UI remains responsive.
- Only communicate background progress through `_emit_event`; keep emitted
  payloads serializable.
- Catch failures inside worker functions and emit an error event. An uncaught
  exception in a daemon thread otherwise disappears from the user workflow.
- Avoid mutating shared history/settings state from multiple threads without
  considering synchronization and atomic file writes.

## Filesystem and Security

- Validate file and folder paths received from JavaScript before using them.
- Never include cookie values or full credential headers in logs or bridge
  responses.
- Keep platform-specific extraction logic in `services/`; the bridge should
  orchestrate services and normalize frontend-facing results.

## Validation

Compile `api/bridge.py`, then trace changed public methods through their
`window.pywebview.api` callers and changed events through all DOM listeners.
For background operations, verify success, failure, and progress behavior.

