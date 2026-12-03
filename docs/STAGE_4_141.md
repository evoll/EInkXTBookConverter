# Stage 4.141 — FB3 relationship path case integrity

## Changes

- Validate internal OPC relationship targets against the archive's actual member names, preserving path case.
- Correct the body relationship comparison to use the exact body part path.
- Add regression tests for image and body targets that differ only by case from their ZIP member names.

## Validation

Automated GitHub Actions validation pending.

## Version

Package version: 0.4.103.
