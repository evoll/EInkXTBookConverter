# Stage 4.148 — release/web version audit gate

## Goal
Prevent a GitHub Pages deployment or desktop release build from proceeding when web assets, API runtime, package metadata or development-stage records are out of sync.

## Changes
- Add reusable `tools/audit_web_version.py` with deterministic checks for package/runtime/web manifest, footer badge, API version probe, installed web assets and stage records.
- Add regression tests for synchronized metadata, package/web version drift and stale stage metadata.
- Run the audit in the main test workflow, GitHub Pages build and desktop release workflow before packaging/deployment.
- Invoke the same audit from manual desktop bundling and installer packaging; reject a manually requested installer version that differs from the package version.
- Keep package version 0.4.108; Stage 4.148 is a development-stage checkpoint, not a release tag.

## Validation
GitHub Actions validation pending.
