# Stage 4.56 — preserve non-GFM table structure in Markdown export

## Finding

The Markdown exporter previously rendered every semantic table as a GFM pipe table. GFM pipe tables require a single header row and cannot represent structural attributes such as `rowspan` or `colspan`. The previous behavior could promote the first data row to a header and discard layout semantics.

## Fix

Pipe-table serialization is now used only when the table has exactly one explicit header row (a single `thead` row, or a first row consisting entirely of `th` cells) and no structural attributes that cannot be represented in GFM. Other tables are serialized through the existing raw-HTML path, which preserves table/group/row/cell tags and escaped attributes.

## Regression coverage

A headerless table with a class and a `rowspan` cell is exported as raw HTML. The test verifies that the class, merged-cell attribute, and all row content remain present, and that no pipe-table header is synthesized.

## Boundary

This improves Markdown output for unsupported GFM table structures. It does not claim that every HTML table feature maps losslessly through every target format.
