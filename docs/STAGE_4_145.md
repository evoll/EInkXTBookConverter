# Stage 4.145 — GitHub Pages API discovery regression

## Problem

The Stage 4.144 same-origin backend detection intentionally probes `/api/health` and, when available, `/api/formats`. The GitHub Pages browser integration test treated every `/api/` request as an unexpected conversion request, so it failed even though all conversions and EPUB repair operations completed in the browser.

## Changes

- Allow only the same-origin health and format capability probes in the static browser integration test.
- Continue failing on any other API path, including `/api/convert`.
- Preserve the assertion that GitHub Pages conversion and EPUB repair do not contact external services.
- Synchronize package and runtime versions to 0.4.107 and update the stage records.

## Validation

Full GitHub Actions run 46892050703 passed all 13 jobs, including browser integration, source checkpoint and Windows/Linux/macOS x64/arm64 desktop bundles.

## CI follow-up

The first corrective run passed Python, package, web and version audits but the browser console recorded the static server's expected 404 for `/api/health`. The integration fixture now intercepts that probe and returns an explicit `unavailable` response, preserving the no-conversion-API test without a console error.
