# Service Layer Instructions

## Scope

Applies to files in `services/`. Also follow the repository-level `AGENTS.md`.

## Downloader Conventions

- Platform downloaders implement the `BaseDownloader` contract: `get_info`,
  `download`, and `crawl_profile`.
- Normalize service results to the established dictionaries with `status`,
  `data`/`file_path`, and `message` on failure.
- Keep normalized metadata compatible with `StudioAPI.get_video_info`:
  `id`, `title`, `uploader`, `thumbnail`, `duration`, `description`,
  `like_count`, `comment_count`, `repost_count`, and `view_count`.
- Reuse `services.utils`, `CookieManager`, and `BaseDownloader` helpers instead
  of duplicating platform-neutral behavior.
- Keep platform URL quirks, headers, API fallbacks, and yt-dlp options inside
  the relevant downloader.
- Progress callbacks must tolerate being absent and should report consistent
  progress/status fields expected by the bridge.

## Media and AI Work

- Resolve FFmpeg through the existing utility functions; do not assume a
  machine-global binary when the bundled `imageio-ffmpeg` path is available.
- Use temporary/intermediate paths safely and clean up only files created by the
  current operation.
- Preserve SRT numbering and timestamp format when transcribing or translating.
- Models and media operations are expensive. Load lazily where possible and do
  not add import-time downloads or network work.

## External Services and Credentials

- Assume TikTok, Douyin, RedNote, Instagram, Facebook, translation, and TTS
  behavior can change independently.
- Never log cookie content, authorization data, or signed media URLs.
- Do not use the repository's real cookie files during tests. Build synthetic
  temporary fixtures and mock HTTP/yt-dlp boundaries.
- Set explicit timeouts for direct HTTP requests and convert upstream failures
  into actionable service error results.

## Validation

Run Python compilation for every changed service. Prefer focused unit tests with
mocked network/process boundaries. If a live smoke test is necessary, test only
the affected platform and avoid publishing or modifying remote content.

