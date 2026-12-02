# Stage 4.133 — strict ZIP end-of-directory handling

## Changes

- Search backwards for an EOCD candidate whose comment length reaches exactly the end of the input.
- This prevents a signature-like byte sequence inside a valid ZIP comment from being mistaken for the actual EOCD.
- Reject archives containing trailing data beyond the EOCD and its declared comment.
- Add browser integration fixtures for a valid comment containing an EOCD signature and for an archive with appended trailing bytes.

## Validation

Full GitHub Actions run 46861256855 passed for commit c796ffc45254aab0b5e943beec7e5e5ffffd5b95, including Python tests, browser integration, Markdown conformance, package/release archive checks, and Windows/Linux/macOS bundles. Verified: Python tests, browser integration, Markdown conformance, web/desktop smoke tests, package/release archive checks, and all Windows, Linux, and macOS desktop bundles.

## Version

Package version: `0.4.95`.
