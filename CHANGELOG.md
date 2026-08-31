# Changelog

All notable changes to ctx are documented here.

## [1.0.1] — 2026
### Changed
- Publish pipeline migrated to token-based upload, fixing the PyPI trusted-publisher
  403 on tag pushes.
- Distribution published on PyPI under the name **`repobundler`** (the `ctx` name is
  reserved by the stdlib and every `ctx*` variant is blocked by PyPI's similar-name
  guard). The CLI command remains `ctx`.
- Fixed nested code fence in the README "Example bundle output" block so it renders
  correctly.

## [1.0.0] — 2026
### Added
- **Stable 1.0.0 release.** Bundle any project into a single markdown file for your
  AI/LLM context: file index, language-tagged code blocks, token & line counts,
  gitignore-aware scanning, filters (`--exclude`, `--lang`, `--include`,
  `--max-files`), `--clipboard`, `--stdout`, `--stats`, and 50+ language detection.
- Zero dependencies, Python 3.8+, local-only (no network calls).
- Automated CI, Docker image, and PyPI publishing.
