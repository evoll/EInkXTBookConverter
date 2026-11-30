# Stage 4.80 — Kobo KEPUB reading-location markup

## Implementation
- Detects KEPUB by `.kepub.epub` or `.kepub` output filename.
- Forces EPUB 3 package generation for KEPUB.
- Injects `span.koboSpan` reading-location chunks with IDs `kobo.<chapter>.<span>`.
- Splits text on sentence boundaries and at a bounded chunk length while preserving exact text, spaces, and mixed-content ordering.
- Leaves regular EPUB output unchanged.
- Preserves pre-existing Kobo spans without nesting them and avoids modifying code/pre/script/style text.

## Verification
- Added ZIP/XHTML tests for chapter-specific IDs, uniqueness, text preservation, long text and regular EPUB isolation.
- Tests verify generated OPF version and KEPUB content file count.

## Scope
Kobo's official guidance describes sideloading `.kepub.epub` as a way to invoke Kobo WebKit. The generated file is Kobo-optimized reflowable EPUB; it is not asserted to cover every proprietary KEPUB feature or to have been validated on physical Kobo hardware.
