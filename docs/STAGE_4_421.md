# Stage 4.421 — bound Android OCR memory and model selection

## Delivered

- Serialize Android OCR operations within each app process so multiple queued books do not allocate page renderers and Tesseract engines at the same time.
- Cap rendered pages at 10 megapixels and keep the ARGB 8888 bitmap required by Tesseract4Android. A maximum raw page bitmap is 40,000,000 bytes (about 38.2 MiB); Tesseract's internal image and renderer memory are additional.
- Validate the offline language against exactly the bundled model set: Russian, English or Russian plus English. Unsupported saved or method-channel values now fail with a clear error instead of reaching a missing-asset lookup.
- Add JVM regression tests for accepted and rejected offline language values.

## Validation

- Existing Android CI runs the Kotlin JVM policy tests, Flutter analysis, conversion unit tests and ARM64, ARMv7 and universal APK builds.
- The lower pixel ceiling bounds the raw page bitmap allocation; peak process memory and OCR accuracy still require device measurement.

## Limits and follow-up

- This stage reduces simultaneous OCR working sets and page bitmap storage but does not reduce Flutter's in-memory PDF input buffer.
- Android supports Russian and English offline only. A configured server retains its separately supported language catalog.
- Follow-up: add selectable invisible-text overlays to the original scanned PDF while preserving page images and geometry.

## Checkpoint

- Base: `86bbc3c35eb8795a3c808d6975fba95cd2ab324b`.
- Product version: 0.4.320; web stage: 4.421; Android build: 4421.
