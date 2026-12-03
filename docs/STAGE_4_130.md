# Stage 4.130 — Unicode-normalized release ZIP path audit

## Scope

Prevent release archives from containing filenames that normalize to the same filesystem path on Unicode-normalizing platforms.

## Changes

- Normalize each archive path to Unicode NFC for collision analysis.
- Reject member names that are not already NFC-normalized.
- Detect collisions using NFC-normalized, case-folded names.
- Add tests for a standalone non-NFC name and for a composed/decomposed filename pair.

## Validation

Regression tests have been added. CI validation is pending and this stage is not yet marked test-passing.

## Version

Package version: `0.4.92`.
