# Web UI Instructions

## Scope

Applies to files in `web/`. Also follow the repository-level `AGENTS.md`.

## Architecture

- The UI is a static, dependency-free SPA: `index.html`, CSS files in `css/`,
  and global module objects in `js/`.
- Preserve script load order in `index.html`; modules communicate through
  globals such as `App`, `Downloader`, `Transcriber`, `Router`, `I18n`,
  `Theme`, and `Utils`.
- Backend calls go through `window.pywebview.api`. Guard calls so the static
  page fails gracefully when the pywebview bridge is unavailable.
- Python-to-JavaScript updates arrive as DOM `CustomEvent`s. Keep event names
  and payload keys synchronized with `api/bridge.py`.
- The HTML platform name `xiaohongshu` maps to backend name `rednote`; preserve
  or deliberately update this alias on both sides.

## UI and Styling

- `DESIGN.md` is authoritative. Preserve the Sage Green token system, nested
  card depth, generous spacing, rounded shapes, and light/dark themes.
- Use variables from `css/variables.css`; avoid unexplained hard-coded colors
  and spacing.
- Cards and containers use color depth rather than borders or shadows. Do not
  add gradients, neon effects, or filled navigation/action icons.
- Keep layout usable at the app's minimum window size of 1024 × 600.
- Extend existing components and utilities before adding one-off styles.

## JavaScript and Content

- Use plain browser JavaScript compatible with the embedded pywebview engine;
  do not introduce bundler-only syntax or package imports.
- Handle rejected bridge promises and restore disabled/loading controls on
  failure.
- Treat metadata from remote platforms as untrusted. Prefer DOM text APIs for
  user-controlled text; do not interpolate unescaped titles/descriptions into
  `innerHTML`.
- When visible text changes, update the Vietnamese and English dictionaries in
  `js/i18n.js` and use `data-i18n`/`I18n.get` where the surrounding UI does.
- Reuse `Utils.showToast` and existing progress patterns for feedback.

## Validation

- Run `node --check` on every changed file under `web/js/`.
- Confirm all referenced element IDs/classes exist in `index.html`.
- For bridge changes, verify the no-bridge fallback and the pywebview path.
- For visual changes, inspect both themes and the 1024 × 600 minimum size, and
  check loading, empty, success, and error states.

