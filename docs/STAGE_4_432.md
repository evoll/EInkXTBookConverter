# Stage 4.432 — preserve Android PDF pages in EPUB

## Changes

- Render PDF pages on-device and retain each page as an image in a matching EPUB section.
- Keep extracted PDF text or offline Russian/English OCR text in that section for reading and search.
- Add a persisted option to retain PDF page images in EPUB or use the existing reflow conversion.
- Bound page count, per-page pixels, each JPEG to 32 MiB, aggregate image bytes to 64 MiB and extracted/OCR text.
- Synchronize package version 0.4.432, web stage 4.432 and Android build 4432.

## Validation

- Flutter analysis and conversion tests passed; all Android APK builds and the Android emulator launch passed; Python and desktop/web CI passed.
- The OCR text is included after each page image; OCR words are not positioned over the image in this EPUB route.
