# Stage 4.89 — browser HUFF/CDIC text decompression

## Changes
- Added a shared HUFF/CDIC decoder for MOBI6 and KF8/AZW3 text record decoding.
- Decoder validates HUFF/CDIC bounds, phrase counts and code indexes; detects recursive phrases.
- Safety limits: 16 MiB dictionary, 64 KiB phrase expansion, 32 nesting levels and caller-specified output cap.
- Added browser decoder unit coverage and a synthetic HUFF-compressed MOBI6 import fixture.
- Package version advanced to 0.4.51.

## Validation
- GitHub Actions run **46540437290** passed all 13 jobs.
- Python suite: **386 passed, 1 skipped**; browser integration successfully imported HUFF-compressed MOBI6, standalone AZW3/AZW8, MOBI6/AZW and EPUB/PDF routes.
- Web/desktop smoke, conformance, package/archive audits and all platform bundles passed.
- GitHub Pages deployment run **46539877833** completed successfully.
