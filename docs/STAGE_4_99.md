# Stage 4.99 — list-item-scoped Markdown footnote fences

## Scope
Prevent an unterminated fenced code block opened in a list item from
masking definitions and references after the list item ends.

## Changes
- Track the list item's content indentation when a fence opens after a list marker.
- End fence protection when a nonblank line leaves that list-item indentation.
- Keep the same list boundary logic in footnote extraction and code masking.
- Add a regression for a literal footnote-like token in list code followed by a
  valid top-level footnote.
- Package version: 0.4.60.

## Validation
CI validation is required before this stage is considered release-verified.
