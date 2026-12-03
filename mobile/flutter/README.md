# EInkXT Book Converter — Flutter client

This is the native Flutter Android client, separate from the legacy WebView application in the android directory.

## Current bootstrap scope

- Native Flutter UI; no WebView and no hosted website.
- Offline import/export through Android's document picker.
- Implemented conversion subset: UTF-8 TXT, Markdown and basic FB2.
- Explicit errors for formats not implemented by this mobile engine.
- Unit tests cover Cyrillic text, paragraph retention, FB2 parsing and unsupported-format rejection.

The device profiles are currently descriptive UI presets. Image resizing, dithering, grayscale conversion, EPUB navigation/CSS, footnotes, embedded assets and full metadata preservation are not yet implemented in this Flutter bootstrap.

## Build

    flutter pub get
    flutter analyze
    flutter test
    flutter build apk --release
