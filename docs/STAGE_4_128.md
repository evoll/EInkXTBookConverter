# Stage 4.128 — portable release ZIP path hardening

## Scope

Strengthen `tools/audit_release_zip.py` so the release ZIP audit rejects archive paths that can be interpreted inconsistently across POSIX and Windows extraction tools.

## Changes

- Reject non-canonical path spellings, including repeated separators and normalized dot components.
- Reject control characters and colon-containing path components, including Windows alternate data stream syntax.
- Reject Windows reserved device names (for example, `CON` and `NUL`) and components ending in a dot or space.
- Require directory-mode ZIP entries to include the conventional trailing slash.
- Add regression tests for these cases.

## Validation

Regression tests were added but have not been executed in this environment. GitHub Actions validation is pending; this stage is not represented as test-passing.

## Version

Package version: `0.4.90`.
