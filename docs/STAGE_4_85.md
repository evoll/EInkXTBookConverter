# Stage 4.85 — browser-only conversion boundary

## Changes
- Browser integration records every HTTP(S) request during local conversion, PDF import/export and EPUB audit/repair.
- The test fails if the static Pages app contacts an external host, while retaining the existing explicit no-API assertion.
- This guards the design requirement that the GitHub Pages edition use same-origin static assets and perform book processing locally, without a remote conversion endpoint.
- Package version advanced from 0.4.46 to 0.4.47.

## Validation
- GitHub Actions run **46530800538** passed all 13 jobs.
- Python suite: **386 passed, 1 skipped**.
- Browser integration passed with the no-external-host assertion active.
- Web/desktop smoke, Markdown conformance, package and release-archive audits, Python-version audit, and Windows/macOS/Linux x64/arm64 bundles passed.
- Browser conversion and EPUB audit/repair remain local; no external conversion server is contacted.
