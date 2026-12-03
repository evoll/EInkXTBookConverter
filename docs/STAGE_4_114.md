## Stage 4.114 — DOCX cross-chapter fragment navigation

The browser DOCX exporter now maintains bookmark maps per chapter and resolves relative links to other EPUB spine items. A cross-chapter fragment becomes a Word anchor hyperlink when its destination chapter contains the referenced HTML ID; external relationships and same-chapter anchors remain supported.

The browser fixture now contains a second spine chapter and validates EPUB → DOCX conversion of a chapter-relative link to the sanitized target bookmark name (hyphens are normalized to underscores).

Package version: 0.4.76.
