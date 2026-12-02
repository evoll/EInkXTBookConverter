# Stage 4.137 — FB3 OPC relationship resolution and nesting limits

## Changes

- Resolve OPC relationship targets relative to their source part.
- Preserve package-absolute relationship target support.
- Reject unsafe URI paths and malformed relationship-part paths.
- Limit nested FB3 package recursion to three container levels.
- Add tests for relative image targets and excessive nested wrappers.

## Validation

GitHub Actions validation pending.

## Version

Package version: 0.4.99.
