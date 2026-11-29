# Stage 4.45 — Markdown link and heading-anchor semantics

## Scope

Verify that semantic Markdown links remain connected to their targets after native EPUB and FB2 export/import, rather than only testing parser HTML conformance or Markdown-to-Markdown serialization.

## Regression coverage added

- Markdown links to explicit ATX heading IDs survive EPUB and FB2 round trips.
- The target heading retains its ID, class and safe data attribute.
- The link's fragment still resolves to that exact heading after import.
- External link destinations containing percent-encoded spaces and query parameters retain their exact URI.
- Link title attributes, including quoted text, survive EPUB and FB2 round trips and remain serializable to Markdown.

Existing tests continue to cover image alt/title semantics, GFM footnote relationships, and alert-block preservation across ebook formats.

## Validation

GitHub Actions run for commit `fa7eb2f9c33e146c6498d7474471c63fe6c591a5` passed:

- Python tests
- Markdown conformance
- Browser integration

## Boundary

This stage verifies selected link and anchor semantics. It does not complete the entire Markdown ↔ EPUB/FB2 semantic audit. Raw HTML preservation/sanitization, nested block structures and broader TXT encoding/round-trip coverage remain for Stage 4.46.
