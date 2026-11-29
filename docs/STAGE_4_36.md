# Stage 4.36 — Markdown active-element subtree filtering

Stage 4.35 filtered active attributes and unsafe URL/CSS values. Stage 4.36 extends the Markdown-derived tree filter to remove active HTML elements and their descendants before export.

## Behavior

- Removes `script`, `iframe`, `frame`, `frameset`, `object`, `embed`, `applet`, `portal`, SVG `foreignObject`, and raw `style` elements with their contents.
- Preserves text immediately following a removed element.
- Emits a diagnostic identifying each removed element category.
- Leaves ordinary semantic HTML and the Stage 4.35 attribute/URL filtering in place.

This remains a conservative Markdown-import filter, not a complete HTML or SVG sanitizer. Other importers retain their own format-specific security handling.

## Validation

Focused regression tests cover active elements, nested active content, removal of element contents, diagnostic reporting, and preservation of surrounding text.
