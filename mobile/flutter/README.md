# EInkXT Book Converter — Flutter client

This is the repository's sole native Flutter Android client; the former root-level WebView Android application has been retired. Its `pubspec.yaml` version is kept identical to the Python package and website; the `+build` suffix is derived from the current development stage. The release audit and CI fail if these values drift.

## Current bootstrap scope

- Native Flutter UI; no WebView and no hosted website.
- Offline import/export through Android's document picker.
- Implemented conversion subset: BOM-aware UTF-8/UTF-16/UTF-32 TXT, deterministic Windows-1251 fallback for legacy Cyrillic text, CommonMark/GFM-aware Markdown, basic FB2, a bounded EPUB 3 adapter that follows OPF spine reading order, and bounded text-oriented DOCX/ODT import.
- Explicit errors for formats not implemented by this mobile engine.
- Unit tests cover Windows-1251 Cyrillic, UTF-8/UTF-16/UTF-32 BOM decoding, wrapped-line reflow, Markdown structure, FB2 body isolation, EPUB metadata/spine order and chapter-boundary preservation across FB2/Markdown/EPUB exports, EPUB 3 multi-chapter output, DOCX/ODT text and metadata import, Office ZIP validation and unsupported-format rejection.

The EPUB adapter validates the first uncompressed `mimetype` entry and its exact `application/epub+zip` declaration, reads metadata and XHTML documents in OPF spine order, retains each spine document as a separate top-level chapter, and writes separate XHTML resources with OPF spine and navigation entries. FB2 and Markdown/TXT exports retain those chapter boundaries and available chapter titles. The adapter still does not preserve nested navigation hierarchy, CSS, images, footnotes, DRM or full metadata/resource relationships. Every ZIP entry CRC is verified during EPUB and Office import. DOCX and ODT are imported as readable text; advanced Word/ODF formatting, embedded resources and package relationships are not preserved. Device profiles remain informational UI presets; image resizing, dithering and grayscale conversion are not yet implemented.

## Build

CI currently validates Flutter 3.50.1 with JDK 17, Android Gradle Plugin 9.1.1, Gradle 9.3.1 and Kotlin Gradle Plugin 2.4.10. Keep these versions aligned with the Flutter stable toolchain requirements.


    flutter pub get
    flutter analyze
    flutter test
    flutter build apk --release
