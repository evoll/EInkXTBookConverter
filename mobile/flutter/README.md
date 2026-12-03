# EInkXT Book Converter — Flutter client

This is the native Flutter Android client, separate from the legacy WebView application in the android directory. Its `pubspec.yaml` version is kept identical to the Python package and website; the `+build` suffix is derived from the current development stage. The release audit and CI fail if these values drift.

## Current bootstrap scope

- Native Flutter UI; no WebView and no hosted website.
- Offline import/export through Android's document picker.
- Implemented conversion subset: UTF-8 TXT, Markdown and basic FB2.
- Explicit errors for formats not implemented by this mobile engine.
- Unit tests cover Cyrillic text, paragraph retention, FB2 parsing and unsupported-format rejection.

The device profiles are currently descriptive UI presets. Image resizing, dithering, grayscale conversion, EPUB navigation/CSS, footnotes, embedded assets and full metadata preservation are not yet implemented in this Flutter bootstrap.

## Build

CI currently validates Flutter 3.50.1 with JDK 17, Android Gradle Plugin 9.1.1, Gradle 9.3.1 and Kotlin Gradle Plugin 2.4.10. Keep these versions aligned with the Flutter stable toolchain requirements.


    flutter pub get
    flutter analyze
    flutter test
    flutter build apk --release
