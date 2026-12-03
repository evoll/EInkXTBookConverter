# Stage 4.157 — native ambiguous-repair regression coverage

## Changes

- Added native regression tests for ambiguous CSS @import repair with two same-basename package resources.
- Added native regression tests for ambiguous content image repair with two candidate resources.
- Verified that selected package paths are rewritten relative to the source stylesheet or XHTML document.
- Verified that a resource outside the exact audit candidate list is rejected and leaves the original content reference unchanged.

## Validation

Pending GitHub Actions for package version 0.4.117.
