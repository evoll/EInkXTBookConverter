# Stage 4.100 — nested-container Markdown footnote fence regression

## Scope
Extend regression coverage for unterminated fenced code opened in a list nested
inside a blockquote, ensuring the fence does not hide following top-level
footnote definitions or references after both containers end.

## Changes
- Add an end-to-end Markdown import regression with a list item inside a
  blockquote, an unclosed fenced code block, a literal footnote-like token in
  that code, and a valid top-level reference/definition after the quote.
- Assert the code token remains literal and the outside footnote resolves.
- This is regression coverage for the shared quote-depth/list-indent boundary
  logic introduced in Stages 4.98–4.99; production behavior is unchanged.
- Package version advanced to 0.4.62.

## Validation
The new regression is committed. GitHub Actions status and workflow-run
visibility are currently empty for this commit; the test has not been executed
in this environment, so CI/test success is not claimed.
