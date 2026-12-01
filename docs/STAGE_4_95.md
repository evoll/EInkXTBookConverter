# Stage 4.95 — blockquote fenced-code footnote isolation

## Scope
Prevent GFM footnote references embedded in fenced code blocks inside blockquotes from being interpreted as active noterefs.

## Changes
- Updated the Markdown footnote code masker to recognize fenced and indented code after stripping blockquote container prefixes for boundary detection.
- Kept masking source-offset preserving: original line contents are blanked without changing line positions or parser input length.
- Added browser-independent regression coverage proving a quoted-code reference stays literal while the same reference outside the fence resolves.
- Package version advanced to 0.4.57.

## Validation
CI run 46641188195 passed: 387 Python tests passed and 1 skipped; browser integration, web smoke, pinned Markdown conformance, release archive/package smoke, Python-version audit, desktop smoke, and Windows x64, Linux x64/ARM64, macOS x64/ARM64 bundles all succeeded. Stage completed.
