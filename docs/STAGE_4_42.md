# Stage 4.42 — GFM autolink and strike compatibility

## Stage 4.41 CI findings
- Python tests: 227 passed, 5 failed, 2 skipped. The failures were caused by over-escaped autolink regex character classes.
- Upstream conformance: 1318/1352 passed, 34 failures, all details retained.

## Stage 4.42 changes and CI
- Corrected autolink regex escaping; URL candidates no longer absorb whitespace and www/email matching works.
- Enabled markdown-it's GFM single-tilde strikethrough option.
- Added trailing named-entity URL handling, XMPP path handling and email trailing-hyphen boundary checks.
- Added regressions for URL/www/email boundaries, single/double tilde behavior and underscore host labels.
- Stage 4.42 Python tests: passed in GitHub Actions. Local pytest: 240 passed.
- Upstream conformance: 1329/1352 passed; 23 failures. Audit valid and full failure details retained.

## Residual categories
- Five raw-HTML tagfilter/security divergences.
- Emphasis delimiter algorithm cases.
- Two autolink boundary cases (to be rechecked after the latest code).
- Project-specific footnote output/label differences.
- Upstream fixture ignore-sentinel case handling.
- Version: 0.4.42.
