# Stage 4.160 — browser resource repair audit count regression

## Changes

The browser fixture contains five missing references: four have one matching package-resource candidate and one has two candidates with the same basename. The audit correctly reports these separately as four unique suggestions and one ambiguous suggestion. The integration assertion incorrectly expected five unique suggestions.

The browser test now asserts all three independent values:
- Missing references: 5
- Unique repair suggestions: 4
- Ambiguous repair suggestions: 1

No production repair behavior changes in this stage.

## Validation

GitHub Actions validation pending for package version 0.4.120.
