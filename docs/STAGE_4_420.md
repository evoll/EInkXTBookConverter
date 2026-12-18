# Stage 4.420 — offline Android PDF OCR

## Delivered

- Android can select and OCR PDF files without a configured server using `PdfRenderer` and Tesseract4Android 4.9.0.
- Russian and English trained data are fetched from the pinned `tessdata_fast` revision by `tools/prepare_android_ocr_models.py`. The script verifies upstream Git blob identifiers, reuses verified cached models and writes downloads atomically into the Android asset directory.
- Both Flutter Android validation and tagged release workflows prepare the same assets before building. Local builds use the same script.
- OCR output is UTF-8, uses localized page headings, and enters the existing offline conversion service as text. User-selected legacy TXT encodings do not corrupt recognized Unicode.
- Input size, page count, per-page render pixels, total recognized characters, DPI and language values are bounded/validated.
- Bundled Apache-2.0 licensing notices are included in APK assets.

## Validation scope

- Python tests, web smoke, browser integration, Markdown conformance, desktop smoke/package builds and version audits run in the Python workflow.
- Flutter analysis and unit tests, Android SAF JVM tests, debug and ARM64/ARMv7/universal APK builds and signing checks run in the Flutter Android workflow.
- The Android emulator smoke job verifies APK installation and app launch. It does not execute PDF OCR. OCR accuracy and peak-memory behavior have not been verified on an emulator or physical device; physical-device testing remains open.

## Limits

- The Android file queue limits each selected book to 128 MiB. The native OCR bridge also rejects inputs above 256 MiB.
- Offline Android OCR supports Russian and English only. Server OCR retains the configured server's broader language set.
- Offline recognition processes every page in a PDF; the server can apply its own `auto` mode.
- Output is reflowed text. Original scanned page geometry, tables, columns, images and hidden text overlays are not preserved.
- OCR accuracy and peak memory still depend on document quality and device capabilities.

## Checkpoint

- Base commit: `51413eb9ce78962bdd48483b7bc052b24def6128`.
- Feature/version commit: `e2461115acc8cc1eb60827ba20fd7ad0d9f15f97`.
- PDF picker and effective-limit correction: `47e22bb1027cbcc50eadca96fe613572d5498391`.
