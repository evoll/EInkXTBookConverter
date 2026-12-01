# Stage 4.95 — blockquote fenced-code footnote isolation

## Scope
Prevent GFM footnote references embedded in fenced code blocks inside blockquotes from being interpreted as active noterefs.

## Changes
- Updated the Markdown footnote code masker to recognize fenced and indented code after stripping blockquote container prefixes for boundary detection.
- Kept masking source-offset preserving: original line contents are blanked without changing line positions or parser input length.
- Added browser-independent regression coverage proving a quoted-code reference stays literal while the same reference outside the fence resolves.
- Package version advanced to 0.4.57.

## Validation
CI validation pending. Stage remains open until the focused regression, full Python suite, browser integration, conformance, packaging, version audit, and platform bundles pass.
