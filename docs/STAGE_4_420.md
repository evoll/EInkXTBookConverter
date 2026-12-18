# Stage 4.420 — offline Android PDF OCR

## Delivered

- Android can OCR PDFs without a configured server using `PdfRenderer` and Tesseract4Android 4.9.0.
- Russian and English trained data are fetched from the pinned `tessdata_fast` revision by `tools/prepare_android_ocr_models.py`. The script verifies upstream Git blob identifiers and writes atomically into the Android asset directory.
- Both Flutter Android validation and tagged release workflows prepare the same assets before building. Local builds use the same script.
- OCR output is UTF-8, uses localized page headings, and enters the existing offline conversion service as text. User-selected legacy TXT encodings do not corrupt recognized Unicode.
- Input size, page count, per-page render pixels, total recognized characters, DPI and language values are bounded/validated.
- Bundled Apache-2.0 licensing notices are included in APK assets.

## Validation

- Flutter analysis and unit tests, Android SAF JVM tests and APK builds/signing checks run in the Flutter Android workflow.
- Python tests and Android emulator/device OCR recognition are validated separately; physical-device recognition remains a manual follow-up.

## Limits

- Offline Android OCR supports Russian and English only. Server OCR retains the configured server's broader language set.
- Offline recognition processes every page in a PDF; the server can apply its own `auto` mode.
- Output is reflowed text. Original scanned page geometry, tables, columns, images and hidden text overlays are not preserved.
- OCR accuracy and peak memory still depend on document quality and device capabilities.
