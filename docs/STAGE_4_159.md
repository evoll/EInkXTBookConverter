# Stage 4.159 — responsive image srcset resource repair

## Changes

- Native EPUB resource audit scans individual URL candidates in `srcset` attributes.
- Browser EPUB resource audit uses the same candidate-level behavior.
- The parser treats commas within data URLs as part of the URL token and retains width/density descriptors.
- Repair application uses exact token spans, changing only the approved URL while preserving other candidates and descriptors.
- Existing fresh-audit and candidate approval checks remain mandatory.

## Regression coverage

Native and browser integration tests include a data URL followed by a missing local candidate with a `2x` descriptor. They verify that only the local candidate is rewritten and the data URL and descriptors remain intact.

## Validation

Pending GitHub Actions for package version 0.4.119.
