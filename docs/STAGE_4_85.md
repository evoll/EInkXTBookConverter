# Stage 4.85 — browser-only conversion boundary

## Changes
- Browser integration records every HTTP(S) request during local conversion, PDF import/export and EPUB audit/repair.
- The test fails if the static Pages app contacts an external host, while retaining the existing explicit no-API assertion.
- This guards the design requirement that the GitHub Pages edition use same-origin static assets and perform book processing locally, without a remote conversion endpoint.
- Package version advanced from 0.4.46 to 0.4.47.

## Validation
- Pending GitHub Actions on this commit: Python tests, browser integration, web/desktop smoke, Markdown conformance, package/archive audits and cross-platform bundles.
