# Stage 4.137 — FB3 OPC relationship resolution and nesting limits

## Changes

- Resolve OPC relationship targets relative to their source part.
- Preserve package-absolute relationship target support.
- Reject unsafe URI paths and malformed relationship-part paths.
- Limit nested FB3 package recursion to three container levels.
- Add tests for relative image targets and excessive nested wrappers.

## Validation

Full GitHub Actions run 46871471978 passed for commit 510257e64f523ede191e57cbee90041b9391c61a: 443 tests passed, 1 skipped; browser integration, web smoke, release archive checks, source checkpoint, and all Windows/Linux/macOS bundles succeeded.

## Version

Package version: 0.4.99.
