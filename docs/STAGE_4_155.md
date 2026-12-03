# Stage 4.155 — exact browser EPUB resource repair

## Changes

- Browser resource auditing follows CSS `url()` and `@import` references.
- External, protocol-relative and fragment-only URLs are excluded from package lookup.
- Repair proposals retain the source file, reference kind and exact content attribute where applicable.
- CSS repairs update only the matching URL/import token in its originating stylesheet.
- XHTML/XML repairs update only the exact matching attribute on the exact source document.
- Query strings and fragments are retained on repaired links.
- A fresh audit is performed immediately before repair; if the audited token has changed, repair aborts instead of applying a broad replacement.

## Regression coverage

Browser integration validates a missing CSS import and a missing CSS URL, confirms that their resources are repaired, and confirms that a text node containing the same missing path is not modified.

## Validation

Pending GitHub Actions for package version 0.4.115.
