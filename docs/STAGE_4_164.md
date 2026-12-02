# Stage 4.164 — browser footnote relationship audit

## Changes

- GitHub Pages now audits EPUB footnote/endnote semantics alongside package-resource references.
- Noteref targets are checked against notes in the same XHTML document.
- Each noteref ID must have a matching backlink inside its target note.
- Orphan notes, missing backlinks, broken backlinks, missing local fragments, duplicate IDs and malformed note relationships are reported.
- The report keeps document scope explicit and does not rewrite note IDs or links.

## Regression coverage

Browser integration includes a valid noteref/backlink pair, an orphan footnote, a note with a missing backlink and a backlink pointing to an unrelated noteref ID.

## Validation

GitHub Actions validation pending for package version 0.4.124.
