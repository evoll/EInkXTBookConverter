# Stage 4.19 — Markdown image alt/title fidelity

Markdown images are represented in the internal model as `img` nodes with `src`, `alt`, and optional `title` attributes. This stage fixes two related loss points.

## Export

- Alt text is escaped using the Markdown inline escape routine so literal closing/opening brackets and backslashes do not prematurely terminate the image label.
- Image destinations use the same angle-bracket destination encoding as links. Whitespace and literal angle brackets are percent-encoded.
- Optional image titles are retained. Backslashes and double quotes are escaped, and line breaks/tabs are normalized to spaces.

## Import

`markdown-it-py`'s default HTML image renderer omits `text_special` tokens when generating the `alt` attribute. As a result, escaped punctuation such as `\]`, `\[`, and escaped backslashes disappeared from imported image alt text. The project's renderer now constructs plain alt text from text, escaped punctuation, inline code, nested images, and soft breaks while stripping formatting tokens, then lets the normal HTML renderer escape the attribute.

## Validation

- Markdown image alt/title round-trip with escaped brackets and backslashes.
- Destinations containing spaces and literal `<`/`>`.
- Image title containing quotes, backslashes, and a line break.
- Native Markdown → EPUB and Markdown → FB2 conversion, with image alt/title checked after re-import.

This is a targeted fix. The complete upstream CommonMark/GFM test suites have not been run locally, and no full conformance claim is made.
