# Stage 4.42 — GFM autolink correction

## Stage 4.41 CI findings
- Python tests: 227 passed, 5 failed, 2 skipped. The failures were caused by over-escaped autolink regex character classes: URL candidates absorbed adjacent text, and www/email candidates were not recognized.
- Upstream conformance: 1318/1352 passed, 34 failures, all details retained. Eleven autolink cases (GFM core 621–631) and extension autolink/interop failures are associated with the regex defect.
- Remaining categories include raw-HTML tagfilter/security differences, emphasis delimiter algorithm cases, single-tilde strikethrough, project footnote HTML/label differences, and the fixture <ignore> sentinel.

## Stage 4.42 changes
- Replaced autolink regex with correctly escaped patterns while retaining punctuation trimming, www/http, FTP, mailto, XMPP, URL normalization and invalid-host checks.
- Added regression coverage for URL/www/email boundaries.
- Version: 0.4.42.

## Validation
Stage 4.41 CI baseline is recorded above. Stage 4.42 must be tested with pytest and a fresh upstream conformance run before final counts are reported.
