# Stage 4.86 — browser-local native MOBI6 adapter

## Changes
- Added browser-only import for unencrypted MOBI6/PalmDB books with strict record bounds, declared text-length checks and a 512 MiB input limit.
- Supports uncompressed and PalmDOC-compressed text, UTF-8/Windows-1252/Shift-JIS, common EXTH metadata and recognized embedded image records.
- Added native MOBI6 output using uncompressed PalmDOC records, a valid PalmDB record table, common EXTH metadata and embedded image references.
- Added MOBI6 to the GitHub Pages input/output catalog and WebAssembly route policy; book conversion remains local with no external server.
- KF8/AZW3, HUFF/CDIC compression and DRM remain explicitly unsupported in this adapter.
- Package version advanced to 0.4.48.

## Validation
- Pending CI: browser round-trip from TXT to MOBI6 to FB2 and an independent synthetic MOBI6 import fixture, plus full Python/browser/package/platform checks.
