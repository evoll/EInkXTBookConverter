# Stage 4.143 — FB3 truthful UTC creation metadata

## Changes

- Generate the FB3 document-info created timestamp from the actual UTC export time.
- Use ISO 8601 with an explicit UTC offset instead of a fixed historical date.
- Add a regression test for valid, timezone-aware generated timestamp metadata.

## Validation

Initial CI identified a test-fixture helper mix-up; corrected in the follow-up commit. Full GitHub Actions run 46881135250 passed for the corrected commit: 452 tests passed, 1 skipped; browser integration, web/package smoke, Markdown conformance, source checkpoint and Windows/Linux/macOS x64/arm64 bundles succeeded.

## Version

Package version: 0.4.105.
