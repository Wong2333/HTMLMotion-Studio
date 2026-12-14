# Changelog

All notable changes to HTMLMotion Studio are documented here. This project follows a simple `MAJOR.MINOR.PATCH` version.

## 0.1.0 — 2026-12-14

Initial public release.

### Added

- `htmlmotion` CLI with `init`, `preview`, `export` and `doctor` subcommands.
- Deterministic export pipeline: local static server → headless Chromium (CDP) → JPEG frames → ffmpeg (H.264 High + AAC, faststart).
- Python standard-library-only exporter (`htmlmotion/`) with its own small CDP/WebSocket client.
- Browser runtime `runtime/htmlmotion.js`: full-screen Canvas stage, audio-synced preview controls, keyboard shortcuts and the `window.htmlmotion` export contract.
- ORBIT starter film: 14 seconds, 1920×1080, Canvas 2D, generated 120 BPM soundtrack, `htmlmotion init` template.
- DOM POSTER example: 9-second SVG/DOM/CSS animation with no Canvas, demonstrating the raw contract.
- Project config (`htmlmotion.project.json`), clip export (`--start/--end`), CRF/preset/quality controls.
- Unit tests for config loading, range-capable preview server, ffmpeg command construction and template/asset integrity.
- GitHub Actions:
  - `ci.yml` — unit tests, JS syntax checks and real smoke exports of both examples as downloadable artifacts.
  - `pages.yml` — deploys a static demo landing page plus both examples to GitHub Pages.
- Documentation: authoring guide, export reference, GitHub publishing guide, example READMEs, MIT license.
- Clear positioning as a general-purpose, code-driven animation toolkit (title sequences, motion graphics, explainers, data stories, UI motion, loops, music videos); audio is optional and the pipeline has no MV-specific assumptions.
- `tools/make_demo_score.py` — standard-library demo soundtrack synthesizer.

### Known limitations

- No in-browser one-click MP4 export; rendering/encoding is done by the local CLI.
- Pages inside `renderAt` that rely on wall-clock time, randomness, or autonomous CSS animations are not deterministic and must be adjusted by the author.
- CJK glyph rendering depends on fonts installed on the export machine.
