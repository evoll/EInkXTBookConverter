# Stage 4.50 — TXT line and paragraph mode cross-format audit

## Scope

Verify that both supported TXT interpretation modes retain their paragraph sequence through the native FB2 and EPUB paths, including mixed newline conventions and whitespace-only separators.

## Regression coverage added

- `line_mode="lines"`: each non-empty source line is represented as a separate paragraph; CRLF and CR are normalized; whitespace-only lines are ignored.
- `line_mode="paragraphs"`: wrapped lines join within a paragraph; whitespace-only blank lines delimit paragraphs; CRLF and CR are normalized.
- TXT → FB2 → EPUB preserves the expected paragraph sequence in both modes.
- FB2/EPUB → TXT → TXT import verifies the body sequence remains intact. Plain-text export includes the ebook's actual metadata title as a leading line; the test explicitly accounts for this existing exporter behavior.

## Validation

GitHub Actions run for commit `cad4db77e912d1c8d7532bbed5e951d96fafe866` passed all jobs:

- Python tests
- Markdown conformance
- Browser integration

## Boundary

These fixtures verify paragraph and line sequence, not exact original byte layout. TXT export normalizes line endings and paragraph spacing; original whitespace and byte encoding are not a lossless archival layer.
