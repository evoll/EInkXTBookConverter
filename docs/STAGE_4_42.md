# Stage 4.42 — GFM autolink and conformance-runner corrections

## Baselines
- Stage 4.41 CI: 1318/1352 passed, 34 failures; provenance audit valid, all failure details retained.
- Stage 4.42 run 8 after regex repair: 1329/1352 passed, 23 failures.
- Stage 4.42 run 10: 1333/1352 passed, 19 failures.
- Stage 4.42 final run 16: **1334/1351 scanned passed, 17 failures, 1 skipped**; provenance audit valid.

## Changes
- Corrected over-escaped regex character classes that caused URL candidates to absorb whitespace and prevented www/email matching.
- Enabled markdown-it's GFM single-tilde strikethrough option.
- Added XMPP path support, email trailing-hyphen boundary checks, named-entity URL trimming, first-host-label underscore compatibility, and GFM-compatible Unicode URI percent encoding.
- Fixed text duplication when rejecting invalid www hostnames.
- Conformance runner accounts for the pinned cmark-gfm extension case 20 crash-only ignore sentinel; report/audit include skipped counts.
- Added regression coverage for all corrected behaviors.

## Final residuals (17)
- Five raw-HTML tagfilter/security divergences (cases 140, 141, 142, 145, 147).
- Nine emphasis delimiter algorithm differences (398, 426, 434, 435, 436, 473, 474, 475, 477).
- Three project footnote HTML/label differences (extension cases 23–25), including deliberate safe handling of hostile labels.
- One upstream sentinel is skipped, not counted as a failure.

## Validation
- Local pytest: 243 passed.
- GitHub Actions Python test job: passed.
- GitHub Actions conformance report audit: valid; full details retained.
- Version: 0.4.42.
