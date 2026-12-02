# Stage 4.132 — browser ZIP extra-field validation

## Scope

Validate ZIP extra-field records before EPUB resources are consumed by the browser conversion engine.

## Changes

- Added bounded TLV parsing for central-directory extra fields.
- Added bounded TLV parsing for local-header extra fields.
- Reject extra fields with incomplete four-byte headers or declared payloads extending beyond their enclosing field.
- Added an EPUB browser integration fixture containing malformed extra fields and asserted that audit fails with a diagnostic.

## Validation

GitHub Actions validation pending.

## Version

Package version: `0.4.94`.
