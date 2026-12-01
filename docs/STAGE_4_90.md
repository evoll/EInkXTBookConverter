# Stage 4.90 — native browser AZW3/KF8 output

## Changes
- Added a browser-local AZW3 writer using PalmDB/KF8 record layout.
- Emits PalmDOC uncompressed text records, FDST, per-chapter skeleton/fragment records, INDX/TAGX indexes and CNCX heading-derived navigation labels.
- Embeds recognized image resources and writes common EXTH metadata.
- Enabled AZW3 output route ID 7 and added text→AZW3→FB2 plus image→AZW3→FB2 browser round-trip tests.
- Referenced non-image resources and KFX remain unsupported.
- Package version advanced to 0.4.52.

## Validation
- GitHub Actions run **46542536444** completed successfully.
- Python suite: **386 passed, 1 skipped**; browser integration passed AZW3 text/image round-trips and all prior format tests.
- Web/desktop smoke, conformance, package/archive audits and all Windows/macOS/Linux bundles passed.
- GitHub Pages deployment run **46542536463** completed successfully.
