# Stage 4.96 — list-container fenced-code footnote isolation

## Scope
Extend Markdown footnote code protection to fenced code blocks opened inside list items, including blockquote/list combinations.

## Changes
- Added a shared container-prefix normalizer for code-fence boundary detection.
- Recognize list markers before fence detection while preserving original source offsets during masking.
- Added regression coverage proving footnote syntax inside list-item fences remains literal and a real reference outside the fence resolves.
- Package version advanced to 0.4.58.

## Validation
CI validation pending. Stage remains open until the focused regression, full Python suite, browser integration, conformance, package audits, version audit, and platform bundles pass.
