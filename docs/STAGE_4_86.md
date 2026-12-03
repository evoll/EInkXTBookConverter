# Stage 4.86 — browser-local native MOBI6 adapter

## Changes
- Added browser-only import for unencrypted MOBI6/PalmDB books with strict record bounds, declared text-length checks and a 512 MiB input limit.
- Supports uncompressed and PalmDOC-compressed text, UTF-8/Windows-1252/Shift-JIS, common EXTH metadata and recognized embedded image records.
- Added native MOBI6 output using uncompressed PalmDOC records, a valid PalmDB record table, common EXTH metadata and embedded image references.
- Added MOBI6 to the GitHub Pages input/output catalog and WebAssembly route policy; book conversion remains local with no external server.
- KF8/AZW3, HUFF/CDIC compression and DRM remain explicitly unsupported in this adapter.
- Package version advanced to 0.4.48.

## Validation
- GitHub Actions run **46534771106** passed all 13 jobs.
- Python suite: **386 passed, 1 skipped**.
- Browser integration passed: TXT→MOBI6→FB2, independent synthetic MOBI6 import, and FB2 image→MOBI6→FB2 image preservation.
- Web/desktop smoke, Markdown conformance, package/archive audits, Python-version audit and Windows/macOS/Linux x64/arm64 bundles passed.
- GitHub Pages deployment run **46533155900** succeeded with the new browser module and WebAssembly route policy.
