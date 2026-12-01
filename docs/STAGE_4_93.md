# Stage 4.93 — AZW8 cover metadata round-trip regression

## Scope
Verify that the native KF8 writer exposed under the AZW8 extension preserves EPUB-declared cover metadata and embedded cover image resources on browser-local conversion.

## Changes
- Added EPUB cover fixture → AZW8 → FB2 browser integration assertions.
- Asserted valid PalmDB/MOBI signature and retained FB2 coverpage/binary payload.
- Package version advanced to 0.4.56.

## Validation
CI validation pending. Stage remains open until browser integration, Python tests, WebAssembly policy, packaging, platform bundles and GitHub Pages deployment succeed.
