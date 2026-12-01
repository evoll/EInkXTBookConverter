# Stage 4.96 — list-container fenced-code footnote isolation

## Scope
Extend Markdown footnote code protection to fenced code blocks opened inside list items, including blockquote/list combinations.

## Changes
- Added a shared container-prefix normalizer for code-fence boundary detection.
- Recognize list markers before fence detection while preserving original source offsets during masking.
- Added regression coverage proving footnote syntax inside list-item fences remains literal and a real reference outside the fence resolves.
- Package version advanced to 0.4.58.

## Validation
- GitHub Actions run 46644216949 completed successfully.
- Python tests, web smoke, browser integration, Python-version audit, Markdown conformance, desktop smoke, package and release-archive smoke, source checkpoint, and Windows x64, Linux x64/ARM64, macOS x64/ARM64 bundles all passed.
- Stage closed.
