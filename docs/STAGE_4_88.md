# Stage 4.88 — browser-local KF8/AZW3/AZW8 import

## Changes
- Added a bounded PalmDB/KF8 reader for standalone AZW3 and MOBI6/KF8 combo containers.
- Decodes uncompressed and PalmDOC text, validates FDST and INDX/TAGX structures, reconstructs XHTML skeleton/fragment sections and resolves embedded image records.
- Enabled AZW3 and AZW8 browser input route IDs and packaged the adapter for desktop/web assets.
- HUFF/CDIC compression, DRM, KFX, native TOC preservation and AZW3 output remain unsupported.
- Package version advanced to 0.4.50.

## Validation
- GitHub Actions run **46538944295** passed all 13 jobs.
- Python suite: **386 passed, 1 skipped**; browser integration successfully imported synthetic AZW3 and AZW8 fixtures, reconstructed fragment text and preserved the embedded image through FB2 export.
- Web/desktop smoke, conformance, package/archive audits and all platform bundles passed.
- GitHub Pages deployment run **46538048963** completed successfully.
