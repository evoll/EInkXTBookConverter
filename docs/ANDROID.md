# Android application

The Android target is transitioning from the original WebView wrapper to a standalone Flutter application with a native Flutter interface and an on-device conversion service. The existing `android/` WebView shell is retained temporarily for backwards-compatible builds while the independent Flutter implementation is developed and validated under `mobile/flutter/`.

## Flutter application

- Native Flutter screens and navigation; no hosted website or embedded WebView.
- Offline file selection and local conversion.
- Current bootstrap milestone supports UTF-8 TXT, Markdown and basic FB2 input/output. Unsupported formats are rejected explicitly; EPUB, MOBI/AZW/KFX, PDF, DOCX/ODT/RTF, images, rich layout and full metadata preservation remain migration work.
- Device presets are represented in the Flutter UI. Screen-specific image transformations are enabled only when the corresponding image pipeline is implemented; text conversion does not claim to resize images.
- Android CI builds a standalone Flutter APK and runs Dart unit tests.

## Legacy WebView shell

The existing `android/` target is a transitional build and still packages the browser application. It must not be described as the final native Android client. Its WebView uses `WebViewAssetLoader`, local bundled assets, SAF file selection and chunked local export. No book contents are sent to a conversion server.

## Release requirements

Before replacing the transitional APK, the Flutter engine must reach feature parity for the documented native format matrix, pass cross-format round-trip and security tests, provide image/metadata/TOC/link/footnote preservation, and pass physical-device tests on both ARMv7 and ARM64. The final package needs a production signing key, launcher icon, offline dependency audit and reproducible release workflow.
