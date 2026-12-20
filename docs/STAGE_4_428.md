# Stage 4.428 — honor Android PDF OCR mode for text conversion

## Changes

- Extract selectable PDF text on-device and retain it when OCR is off or when auto mode finds at least 24 non-whitespace characters on a page.
- OCR only the pages selected by auto/all mode. Forward the selected mode to both PDF-to-book/document conversion and searchable PDF output.
- Keep the 1,000-page source and OCR bounds, 10-megapixel render limit and 16 Mi-character text limit.
- Synchronize package version 0.4.327, web stage 4.428 and Android build 4428.

## Validation

- Added policy coverage for off, auto, all and invalid OCR modes. CI validation is pending for this stage.
