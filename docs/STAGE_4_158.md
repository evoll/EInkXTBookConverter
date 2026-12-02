# Stage 4.158 — inline CSS resource repair

## Changes

- Native EPUB resource audit detects CSS URLs inside inline style attributes; the approval application path now rewrites the exact CSS token instead of treating the whole style value as a URL.
- Browser EPUB audit detects local url() references in XHTML style attributes.
- Browser repair updates only the audited style attribute and exact CSS URL token, preserving other declarations and the quote style.
- Both engines continue to require explicit candidate approval and a fresh audit.

## Regression coverage

Native tests verify the suggestion, selected candidate, relative path rewrite and unchanged surrounding declaration. Browser integration verifies an inline style reference is repaired while a text node containing the same missing path remains unchanged.

## Validation

Pending GitHub Actions for package version 0.4.118.
