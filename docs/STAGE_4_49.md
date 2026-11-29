# Stage 4.49 — TXT wrapped-paragraph whitespace normalization

## Scope

Correct paragraph-mode TXT import so line wrapping does not create doubled spaces and mixed newline conventions are normalized consistently.

## Implementation

- Normalize CRLF and CR to LF before paragraph parsing.
- Treat blank lines containing spaces or tabs as paragraph separators.
- Join wrapped lines inside a paragraph with one space, trimming horizontal whitespace immediately around the line break.
- Keep `line_mode="lines"` as the separate mode for preserving each non-empty source line as its own paragraph.

## Regression fixture

A mixed CRLF/CR source containing trailing spaces on a wrapped line and a whitespace-only blank separator now imports as exactly two paragraphs: `First wrapped` and `Second Third`.

## Validation

GitHub Actions run for commit `5de4b46587c9cd481ea23a97fa32f853f45b26ac` passed the Python test job and Markdown conformance; browser integration was still completing at the time this note was prepared.

## Boundary

This fixes whitespace around TXT paragraph wraps. It does not infer chapter headings or reconstruct poetry/layout from plain text; those remain format-specific heuristics or user-selected line interpretation.
