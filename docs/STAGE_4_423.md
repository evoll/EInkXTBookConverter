# Stage 4.423 — page-accurate searchable PDF overlays

## Delivered

- Map OCR word rectangles from rendered bitmap coordinates back into PDF page coordinates through PDFium's page-position converter, carrying the page's intrinsic rotation and effective crop into placement.
- Rotate and width-fit invisible OCR words to the mapped boxes instead of using fixed horizontal pixel-to-point arithmetic.
- Account for non-zero MediaBox origins while preserving the original page boxes and visible artwork.
- Close PDFium bitmap and page handles per page and write output to a unique temporary sibling file before replacing the destination.
- Reject source/destination paths that resolve to the same file and remove incomplete temporary output after a failed write.

## Validation scope

- Existing CI matrix exercises searchable PDF page retention and selectable text extraction; the update adapts that deterministic renderer fixture to the page-coordinate converter interface.
- Representative scans with unusual rotation/crop combinations still need visual and OCR-quality review because the mapping cannot correct inaccurate Tesseract boxes.

## Limits

- Searchable overlays remain available in native Desktop and self-hosted API conversions only.
- Word boxes do not provide full typographic reconstruction for complex scripts, tables, or multi-column layouts. OCR quality depends on installed language models.

## Checkpoint

- Product version: 0.4.322; web stage: 4.423; Android build: 4423.
