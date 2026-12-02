# Stage 4.162 — footnote backlink integrity audit

## Changes

- The navigation audit now validates both directions of EPUB footnote relationships.
- It identifies orphan footnotes/endnotes without an incoming noteref.
- It checks that every noteref ID pointing to a note has a corresponding backlink from inside that note.
- It reports backlinks that point to an unrelated or nonexistent noteref ID.
- Multiple references to the same note are supported and checked individually.
- Desktop's EPUB audit includes these diagnostics alongside resource audit findings.

## Safety

This stage adds read-only diagnostics. It does not rewrite note IDs, noteref links or backlinks, and it does not change imported book content.

## Validation

GitHub Actions validation pending for package version 0.4.122.
