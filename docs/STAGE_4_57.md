# Stage 4.57 — preserve semantic table cell content in Markdown export

## Findings

The Markdown exporter could still reinterpret malformed HTML table headers as GFM headers, and it flattened block-level or multiline cell content into inline text. GFM pipe tables cannot represent these structures without changing their meaning.

## Fix

- A `thead` row is eligible for GFM output only when it contains at least one cell and every header cell is a `th`.
- Cells containing block-level descendants (paragraphs, lists, preformatted blocks, nested tables, etc.) fall back to raw HTML.
- Cells whose rendered inline content contains line breaks fall back to raw HTML.
- Raw HTML serialization preserves the source table structure and escaped text/attributes.

## Regression coverage

Added tests for a `thead` containing `td` cells and for a table with a paragraph in a header cell plus multiline data-cell text.

## Boundary

This prevents these specific lossy GFM conversions; it does not claim complete semantic equivalence for all HTML table constructs across every output format.
