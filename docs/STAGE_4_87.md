# Stage 4.87 — browser-local MOBI-compatible AZW

## Changes
- Added AZW input and AZW output through the browser-local MOBI6-compatible reader/writer.
- Enabled input format ID 3 and output format ID 11 in the WebAssembly route policy.
- Added synthetic AZW input and text→AZW→FB2 round-trip browser coverage.
- Package version advanced to 0.4.49.

## Validation
- GitHub Actions run **46536905040** passed all 13 jobs.
- Python suite: **386 passed, 1 skipped**; browser integration, web/desktop smoke, conformance, package/archive audits and all platform bundles passed.
- GitHub Pages deployment run **46536905046** completed successfully.
- This route intentionally covers only MOBI6-compatible AZW; KF8/AZW3 remains a separate format adapter.
