# Stage 4.426 — offline searchable PDF output on Android

## Result

Added an opt-in Android PDF-to-PDF OCR path. It retains each source page and appends invisible, selectable word text from on-device Tesseract. Existing PDF-to-ebook/document conversion remains the default reflow route.

## Implementation

- Added pinned PDFBox Android 2.0.27.0 for loading, rendering and appending content streams, plus JP2ForAndroid for embedded JPEG 2000 images; set Android compileSdk to 37 while keeping targetSdk unchanged.
- Use Tesseract word bounding rectangles and map them through crop-box offsets and 0, 90, 180 or 270 degree page rotation.
- Embed Roboto or Noto Sans from Android's system font directory for Unicode Russian/English text.
- Expose the operation through the existing PDF OCR method channel and return a separate `_searchable.pdf` copy.
- Preflight crop/rotation dimensions before PDF rendering and pass the bounded PDFBox bitmap directly to OCR; bound input to the Flutter app's 128 MiB read cap (256 MiB native guard), output to 256 MiB, page count to 1,000, rendered page area to 10 megapixels and recognized text to 16 Mi characters.
- Document the page-preservation, memory and PDF-signature behavior in `docs/PDF_OCR.md`.

## Version

- Python package, runtime and web manifest: 0.4.325.
- Cross-platform stage: 4.426.
- Android version/build: 0.4.325+4426.

## Verification

The change is committed to `main`; GitHub Actions will validate Android/Flutter compilation and the repository's existing checks. Device OCR layout, supported PDF edge cases and font availability require a physical-device run; the CI emulator does not establish OCR accuracy or visual alignment.
