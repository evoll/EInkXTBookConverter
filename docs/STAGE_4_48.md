# Stage 4.48 — legacy TXT encoding diagnostics

## Scope

Make the deterministic legacy-codepage fallback behavior observable and verify that users can override ambiguous automatic selection.

## Regression coverage added

- A Windows-1252 sample containing `é` demonstrates that automatic legacy fallback is not reliable charset detection and is marked low-confidence.
- An explicit `encoding="cp1252"` override decodes the same source correctly.
- Legacy fallback diagnostics count non-whitespace control characters and include the count in the warning.
- Existing Windows-1251 fallback tests continue to verify the deterministic order and heuristic warning.

## Validation

GitHub Actions run for commit `1b53858e58d7cbbdc3ca6eadafdf2b25a61c9c5a` passed:

- Python tests
- Markdown conformance
- Browser integration

## Boundary

The converter does not claim statistical charset detection. When a text file lacks a BOM and is not valid UTF-8, the fallback is deterministic but ambiguous; explicit encoding selection remains the reliable way to override it.
