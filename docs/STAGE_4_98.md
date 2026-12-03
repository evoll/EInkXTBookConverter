# Stage 4.98 — blockquote-scoped Markdown footnote fences

## Scope
Prevent an unterminated fenced code block inside a blockquote from masking
Markdown footnote definitions and references after the blockquote ends.

## Changes
- Track the blockquote nesting depth at which a fence opens.
- End the fence's protection when the source leaves that blockquote container.
- Apply the same boundary rule during footnote-definition extraction and
  reference masking, keeping the two passes consistent.
- Add a regression with a literal footnote-like token in quoted code and a
  valid top-level footnote following an unclosed quoted fence.
- Package version: 0.4.59.

## Validation
CI validation is required before this stage is considered release-verified.
