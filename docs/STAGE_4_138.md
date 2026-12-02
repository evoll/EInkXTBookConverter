# Stage 4.138 — FB3 relationship integrity validation

## Changes

- Validate the OPC Relationships root and required relationship fields.
- Reject duplicate relationship IDs.
- Reject ambiguous relationship-part paths.
- Do not treat external relationships as internal package resources.
- Add regression tests for duplicate IDs and ambiguous relationships parts.

## Validation

Full GitHub Actions run 46872612155 passed for commit 6786f3ccac10ef64ad10c0da659fec95affb1e38: 445 tests passed, 1 skipped; browser integration, web smoke, release archive checks, source checkpoint, and all Windows/Linux/macOS bundles succeeded.

## Version

Package version: 0.4.100.
