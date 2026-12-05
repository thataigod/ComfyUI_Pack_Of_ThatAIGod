# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [1.4.0] - Unreleased

### Added
- Dynamic Resolution Selector node with multi-select aspect ratios, constraint mode (max/min side), and custom W:H ratio
- Dynamic Resolution Picker and Resolution Selector: configurable divisibility (nearest multiple, 1–512 powers of two) applied to base and scaled dimensions
- Frontend UI for batch-selecting aspect ratios (Select All, Portraits, Landscapes)
- Image Saver Plus: AVIF output (8/10-bit YUV420, sRGB/HDR/HDR PQ, CRF, still or animated) and EXR output (16/32-bit float, sRGB/HDR/linear/ACEScg)
- Image Saver Plus: 16-bit PNG output and PNG grayscale/RGB/RGBA channel conversion

### Changed
- `safe_import` now catches all exceptions instead of only `ImportError` for robustness

### Fixed
- Camera: cache now includes dimensions (rounded to 8), geometry-honest custom angles/views (elevation 90), LRU bag cap, empty-deck guard, safe option loading, frontend Mid-Sizes parity
- Image Saver Plus: AVIF saves at heights above SVT-AV1's 8704 px limit (e.g. 48 MP portrait images) now fall back to Pillow/libavif instead of failing

## [1.3.0] - 2026-05-30

### Added
- Image Saver Plus node with format selection (PNG/JPEG/WebP), quality/compression control, and optional text sidecar
- `%date:FORMAT%` template variable support (e.g. `%date:yyyy_MM_dd%`) in filename prefixes
- `%counter%` template variable for placing the sequential number anywhere in the filename
- `{A|B|C}` inline choice syntax in Wildcard Reader (pipe-separated; pick one option at random)
- 4th "Reasoning Content" output socket on LLM Chat node
- Streaming now extracts reasoning content separately from the clean response

### Changed
- Counter scanning now uses actual filesystem state to prevent overwrites when `%counter%` is used
- Wildcard `{A/B/C}` choices resolved after wildcard expansion

## [1.2.0] - 2026-05-30

### Added
- Retry with exponential backoff for transient HTTP errors (429, 502, 503) and network errors in LLM streaming
- Mtime-based file content cache in WildcardReader, eliminating redundant disk reads
- Python docstrings on all public classes and functions
- CHANGELOG.md and CONTRIBUTING.md
- Tests for retry logic and wildcard content caching (203 total tests)

### Changed
- Removed `del api_key` security theater (Python strings are immutable)
- Added debug logging to `fetch_openrouter_credits` on failure
- Fixed CI mypy step to run directly in project root instead of temp directory copy hack

### Fixed
- Added `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/` to `.gitignore`

## [1.1.0] - 2026-05-15

### Added
- LLM Chat node with OpenRouter and local LLM support
- LLM Fallback Switch node
- Dynamic Resolution Picker with 12 aspect ratio presets
- Wildcard Reader with deterministic, random, and no-repeat deck modes
- Sequential Image Loader with natural sort ordering
- Upscale By Max Side node
- Truncate LLM Thinking node
- Streaming WebSocket responses for LLM output
- Response caching (last 10 requests)
- Vision support for multimodal LLM models
- Pre-commit hooks (ruff, mypy, trailing whitespace)
- GitHub Actions CI across Python 3.10-3.14
- 194 tests with 99% code coverage
