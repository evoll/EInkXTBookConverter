# Stage 4.93 — AZW8 cover metadata round-trip regression

## Scope
Verify that the native KF8 writer exposed under the AZW8 extension preserves EPUB-declared cover metadata and embedded cover image resources on browser-local conversion.

## Changes
- Added EPUB cover fixture → AZW8 → FB2 browser integration assertions.
- Asserted valid PalmDB/MOBI signature and retained FB2 coverpage/binary payload.
- Package version advanced to 0.4.56.

## Validation
- GitHub Actions run 46601996381 passed: Python tests, browser integration, WebAssembly policy, web/desktop smoke, package and release archive audits, Python-version audit, Markdown conformance, and all Windows/Linux/macOS x64/ARM64 bundles.
- The initially cancelled macOS ARM64 bundle was rerun and passed within the same workflow run.
- GitHub Pages deployment 46601230333 succeeded for the unchanged web application assets; Stage 4.93 changes are regression tests and package/docs metadata, not browser runtime code.

Stage completed.