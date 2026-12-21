# Stage 4.430 — bound browser PDF text processing

## Changes

- Count selectable text extracted from every PDF page together with OCR output against the 16-million-character browser safety cap.
- Reject oversized text before OCR work continues, including PDFs whose selectable text would have bypassed the OCR-only counter in auto mode.
- Include `web/searchable-pdf.js` in the installed static web asset set.
- Synchronize package version 0.4.329, web stage 4.430 and Android build 4430.

## Validation

- Python regression coverage checks that selectable and OCR text share the same cumulative limit.
- Web version audit and browser integration validate the synchronized static assets.
