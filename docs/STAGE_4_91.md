# Stage 4.91 — browser cover metadata preservation

## Changes
- Extract EPUB3 manifest `cover-image` and EPUB2 `meta name="cover"` cover declarations.
- Extract FB2 `coverpage` references and preserve cover bytes/media type in the shared browser book model.
- Preserve cover resources and EXTH cover index in browser MOBI6/AZW and AZW3/KF8 output.
- Added browser round-trip tests using a manifest-declared EPUB cover and FB2 cover assertions.
- Package version advanced to 0.4.54.

## Validation
- GitHub Actions run **46543935661** succeeded.
- Python suite: **386 passed, 1 skipped**.
- Browser integration: **1 passed**, including EPUB cover metadata → AZW3 → FB2, MOBI/AZW cover and AZW3 cover image round-trips.
- Desktop/web smoke, package/archive audits, conformance, Python-version audit and all Windows/Linux/macOS bundles passed.
