# Stage 4.31 — Markdown footnote definitions in containers

## Scope

This stage extends the native GitHub-style footnote adapter from top-level definitions to common blockquote and list-item container forms. It is a focused semantic improvement, not a declaration of full GFM footnote grammar conformance.

## Implementation

- Definition recognition accepts blockquote prefixes and optional list markers.
- Continuation lines are collected only while they remain in the same quote container or meet the list indentation rule.
- Container prefixes are removed from the note body before the Markdown parser renders it.
- Fenced code in blockquotes is tracked so `[^label]: ...`-looking lines inside it remain literal.
- Duplicate and undefined-reference diagnostics continue to use the existing behavior.

## Regression coverage

- Footnote definition inside a blockquote, including an indented continuation.
- Footnote definition represented as a list item.
- Footnote-looking syntax inside a blockquote fenced code block is not extracted.

## Validation

Run the Python suite, Node.js security/report tests, Python compileall, and JavaScript syntax checks for the current web modules.

## Known limits

Complex nested lists, mixed quote/list indentation, lazy continuation lines, and the complete upstream GFM footnote fixture set still require broader conformance testing. The project does not claim complete CommonMark/GFM conformance.
