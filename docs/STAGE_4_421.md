# Stage 4.421 — bound Android OCR memory and model selection

## Delivered

- Serialize Android OCR operations within each app process so multiple queued books do not allocate page renderers and Tesseract engines at the same time.
- Render page bitmaps as RGB 565. At the existing 20-megapixel ceiling, the raw page bitmap uses up to 40 MiB instead of 80 MiB for ARGB 8888, excluding renderer and OCR-library working memory.
- Validate the offline language against exactly the bundled model set: Russian, English or Russian plus English. Unsupported saved or method-channel values now fail with a clear error instead of reaching a missing-asset lookup.
- Add JVM regression tests for accepted and rejected offline language values.

## Validation

- Existing Android CI runs the Kotlin JVM policy tests, Flutter analysis, conversion unit tests and ARM64, ARMv7 and universal APK builds.
- Pixel conversion reduces the raw page bitmap's theoretical maximum by half; peak process memory and OCR accuracy still require device measurement.

## Limits and follow-up

- This stage reduces simultaneous OCR working sets and page bitmap storage but does not reduce Flutter's in-memory PDF input buffer.
- Android supports Russian and English offline only. A configured server retains its separately supported language catalog.
- Follow-up: add selectable invisible-text overlays to the original scanned PDF while preserving page images and geometry.

## Checkpoint

- Base: `86bbc3c35eb8795a3c808d6975fba95cd2ab324b`.
- Product version: 0.4.320; web stage: 4.421; Android build: 4421.
