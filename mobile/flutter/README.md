# EInkXT Book Converter — Flutter client

This is the repository's sole native Flutter Android client; the former root-level WebView Android application has been retired. Its `pubspec.yaml` version is kept identical to the Python package and website; the `+build` suffix is derived from the current development stage. The release audit and CI fail if these values drift.

## Current bootstrap scope

- Native Flutter UI; no WebView and no hosted website.
- Offline import/export through Android's document picker.
- Implemented conversion subset: BOM-aware UTF-8/UTF-16/UTF-32 TXT, deterministic Windows-1251 fallback for legacy Cyrillic text, CommonMark/GFM-aware Markdown, basic FB2, a bounded EPUB 3 adapter that follows OPF spine reading order, bounded DOCX/ODT import with embedded local raster resources, native DOCX/ODT export with heading hierarchy, core metadata and embedded raster images, and HTML/XHTML import with metadata and structure extraction.
- Explicit errors for formats not implemented by this mobile engine.
- FB2 import recursively preserves nested section titles and paragraph order, including parent content surrounding nested chapters. DOCX import recognizes all built-in Heading 1–9 paragraph styles as section boundaries and retains their text/content order in Markdown, FB2 and EPUB exports. Unit tests cover Windows-1251 Cyrillic, UTF-8/UTF-16/UTF-32 BOM decoding, wrapped-line reflow, Markdown structure, FB2 body isolation, EPUB metadata/spine order and chapter-boundary preservation across FB2/Markdown/EPUB exports, EPUB 3 multi-chapter output, DOCX/ODT text and metadata import, DOCX/ODT export round trips with Heading 1–9 boundary retention, Office ZIP validation, HTML active-content filtering, and unsupported-format rejection.

The EPUB adapter validates the first uncompressed `mimetype` entry and its exact `application/epub+zip` declaration, reads metadata and XHTML documents in OPF spine order, retains each spine document as a separate top-level chapter, and writes separate XHTML resources with OPF spine and navigation entries. FB2 and Markdown/TXT exports retain those chapter boundaries and available chapter titles. The adapter preserves nested EPUB 3 navigation hierarchy on import and writes nested navigation entries on export. External HTTPS/mailto TOC destinations are safely ignored as non-local resources, while fragment-only links resolve against their current navigation document; no external resource is fetched. CSS, images, footnotes, DRM and full metadata/resource relationships are not yet preserved. Every ZIP entry CRC is verified during EPUB and Office import. DOCX and ODT import as readable text with recognized heading boundaries and metadata. Native DOCX/ODT export writes interoperable OPC/ODF packages with paragraph and heading structure, line breaks, tabs, core metadata and embedded PNG/JPEG/GIF/WebP image parts with matching relationship/manifest entries, alternative text and aspect-ratio-preserving inline frames. Import resolves local package image references under the existing ZIP/resource limits, checks declared and actual media types, image signatures and dimensions, and keeps image bytes in the book model; external image targets are never fetched and unsupported images fall back to alt text. Advanced Word/ODF formatting, tables, semantic list structures, styles, bookmarks, footnotes, comments, tracked changes and complex page layout are not yet preserved. HTML/XHTML import extracts metadata, maps heading boundaries to sections/chapters for Markdown and EPUB output, and extracts paragraphs, lists, tables, blockquotes and image alt text while discarding scripts, styles, embedded objects and active content; links, CSS and image bytes are not retained; HTML input is limited to 32 MiB and 256 nested levels. Reader profiles now apply per-device maximum image dimensions to static PNG/JPEG assets when image preparation is enabled. Users can choose grayscale conversion, 16-level Atkinson dithering and JPEG quality. Animated GIF, WebP and APNG assets are preserved unchanged; image processing is bounded to 16 megapixels per decoded image. Transformations run locally before FB2/EPUB export.

## Reader profiles

The mobile profile IDs match the shared Python and browser settings: `generic`, `x4`, `xteink_x3`, `kobo_clara_bw`, `pocketbook_era`, `kindle_paperwhite` and `custom`. Generic is the initial default. Each built-in preset restores its complete image size, optimization and JPEG-quality defaults; grayscale remains opt-in.

## Build

CI and tagged release builds use the committed `pubspec.lock` with `flutter pub get --enforce-lockfile`. They validate Flutter 3.50.1 (Dart 3.14), minimum Dart SDK constraint 3.13.0, JDK 17, Android Gradle Plugin 9.5.3, Gradle 9.9.3 and Kotlin Gradle Plugin 2.4.10. The mobile app uses file_picker 13.4.1, xml 7.1.0, markdown 7.3.1 and flutter_lints 6.0.0; archive 4.7.1, html 0.15.7 and image 4.13.1 remain current.


    flutter pub get --enforce-lockfile
    flutter analyze
    flutter test
    flutter build apk --release
