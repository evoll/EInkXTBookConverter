# Stage 4.34 — container-aware Markdown extension diagnostics

The advisory extension scanner now uses CommonMark parser source maps instead
of assuming code fences begin at the left margin.

## Behavior

- Masks fenced and indented code blocks based on parser token source ranges.
- Correctly handles code fences inside blockquotes and list containers.
- Masks inline code spans with matching backtick-run lengths, including spans
  that cross line breaks.
- Preserves source offsets and line breaks while masking.
- Does not warn for project-supported ATX heading attributes, GFM alerts, or
  GFM-style footnotes.
- Continues to warn about math notation, wiki links, and MDX/custom components
  that are not natively represented by the book model.

This scanner is advisory and does not replace the pinned upstream CommonMark
and GFM conformance suites.

## Validation

Added regression tests for blockquote/list-contained fences, multiline inline
code spans, and real extension syntax following masked code.
