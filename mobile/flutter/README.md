# EInkXT Book Converter — Flutter client

This is the repository's sole native Flutter Android client; the former root-level WebView Android application has been retired. Its `pubspec.yaml` version is kept identical to the Python package and website; the `+build` suffix is derived from the current development stage. The release audit and CI fail if these values drift.

## Current bootstrap scope

- Native Flutter UI; no WebView and no hosted website.
- Offline import/export through Android's document picker.
- Implemented conversion subset: BOM-aware UTF-8/UTF-16/UTF-32 TXT, deterministic Windows-1251 fallback for legacy Cyrillic text, CommonMark/GFM-aware Markdown and basic FB2.
- Explicit errors for formats not implemented by this mobile engine.
- Unit tests cover Windows-1251 Cyrillic, UTF-8/UTF-16/UTF-32 BOM decoding, wrapped-line reflow, Markdown headings/inline markup/nested lists/fenced code/image alt text, paragraph retention, FB2 parsing and unsupported-format rejection.

The device profiles are currently descriptive UI presets, clearly marked as informational in the app. Image resizing, dithering, grayscale conversion, EPUB navigation/CSS, footnotes, embedded assets and full metadata preservation are not yet implemented in this Flutter bootstrap.

## Build

CI currently validates Flutter 3.50.1 with JDK 17, Android Gradle Plugin 9.1.1, Gradle 9.3.1 and Kotlin Gradle Plugin 2.4.10. Keep these versions aligned with the Flutter stable toolchain requirements.


    flutter pub get
    flutter analyze
    flutter test
    flutter build apk --release
