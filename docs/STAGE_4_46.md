# Stage 4.46 — safe HTML and nested block semantics

## Scope

Extend the semantic audit from parser output to native ebook serialization and re-import.

## Regression coverage added

- Safe raw inline HTML (`<mark>`) and its `data-label` attribute survive Markdown → EPUB → import and Markdown → FB2 → import.
- Entity values are checked semantically after XML/HTML parsing and serialize back to the same Markdown markup.
- A blockquote containing nested unordered lists and a deeper ordered list retains its container hierarchy and text through both native EPUB and FB2 round trips.
- Existing security tests continue to verify that active HTML subtrees, unsafe URL schemes and event-handler attributes do not reappear in EPUB or FB2 output.

## Validation

GitHub Actions run for commit `03b45c7ba2d3c581e41e82766f936b980a96c8f0` passed:

- Python tests
- Markdown conformance
- Browser integration

## Boundary

This stage verifies selected safe-HTML attributes and nested block structures. It does not complete the entire native text-format audit. Broader TXT encoding/round-trip fixtures and diagnostics for unsupported versus lossy constructs remain open.
