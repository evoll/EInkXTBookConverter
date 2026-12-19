# Stage 4.422 — searchable scanned PDF output

## Delivered

- Added an opt-in PDF-to-PDF path that keeps each source page and merges an invisible, selectable OCR text layer over it.
- Reuses the native OCR language, mode and DPI options; Desktop exposes and persists the new option. The self-hosted native API accepts it in conversion options.
- Applies a 256 MiB input ceiling, 1,000-page ceiling, 10-megapixel render ceiling and 16 Mi-character OCR text limit.
- Leaves regular PDF export reflowed and unchanged unless the option is enabled.

## Validation scope

- CI validates Python tests, web/package smoke checks, Desktop packaging and the synchronized version metadata.
- OCR engine rendering and text placement require validation against representative scanned PDFs and rotated/cropped pages; device-specific OCR behavior remains dependent on the configured Tesseract models.

## Limits

- This initial path is for native Desktop and self-hosted API PDF-to-PDF conversion. Browser-local Web and offline Android do not create the overlay.
- Text placement follows OCR word boxes and may not precisely match unusual page rotations, crop boxes or complex scripts.

## Checkpoint

- Product version: 0.4.321; web stage: 4.422; Android build: 4422.
