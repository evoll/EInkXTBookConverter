# Stage 4.427 — Android OCR mode parity and Metalio profiles

## Changes

- Android searchable PDF now applies the selected OCR mode. Auto mode extracts existing page text and skips OCR when it contains at least 24 non-whitespace characters, matching the browser rule. All mode OCRs every page. Off mode is rejected with a localized explanation.
- Added `metalio_eink4` (800 × 480, 800 px image cap, JPEG quality 88) and `metalio_eink4_plus` (684 × 1216, 1216 px image cap, JPEG quality 90) to the shared device profile catalog used by native conversions, Desktop, browser and Android. Grayscale remains opt-in.
- Synchronized package version 0.4.326, web stage 4.427 and Android build 4427.

## Validation

CI builds debug, ARM64, ARM32 and universal Android APKs, verifies production signatures when configured, and runs an Android emulator install/launch smoke test. Python, browser integration, web and desktop build workflows remain part of the same validation gate.

## Device specification source

Metalio E-Ink 4 is listed at 800 × 480 and E-Ink 4 Plus at 684 × 1216 by [Mechdiy](https://mechdiy.com/products/metalio-e-ink4-ai-e-reader-e-ink-touchscreen-with-a-white-protective-case-and-a-hanging-strap) and [LitNXT](https://www.litnxt.com/pages/metalio-e-ink4). Profile dimensions use the listed panel dimensions. The selected JPEG quality values are converter defaults, not device requirements.
