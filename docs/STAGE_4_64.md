# Stage 4.64 — complete common MOBI EXTH metadata mapping

## Metadata mapping
- EXTH 104: ISBN/identifier.
- EXTH 106: publication date.
- EXTH 113: ASIN identifier.
- EXTH 503: updated title, overriding the legacy full-title field.
- EXTH 524: language.

## Regression
A synthetic MOBI file with these EXTH entries verifies title precedence and metadata extraction.
