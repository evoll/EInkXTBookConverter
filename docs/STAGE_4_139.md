# Stage 4.139 — FB3 relationship target integrity

## Changes

- Validate that internal body relationship targets resolve to an existing package member.
- Validate that internal image relationship targets resolve to existing package members.
- Reject relationship TargetMode values other than Internal or External.
- Add regression tests for missing body targets, missing image targets and invalid TargetMode.

## Validation

Automated GitHub Actions validation pending.

## Version

Package version: 0.4.101.
