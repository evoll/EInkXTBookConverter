# Stage 4.147 — web/build version synchronization

## Goal
Keep GitHub Pages, self-hosted web assets, Python package and desktop/build artifacts on a verifiable version line.

## Changes
- Add `web/version.json` with package version and development stage.
- Show the web asset version in the footer.
- Compare the browser manifest with the self-hosted API runtime version and flag stale web/API combinations.
- Package the manifest with installed web assets.
- Extend regression tests to enforce package/runtime/README/changelog/roadmap/web-manifest/footer agreement.

## Validation
Full GitHub Actions validation pending.
