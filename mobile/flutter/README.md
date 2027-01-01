## Stage 4.420 — offline Android PDF OCR

- Android can OCR PDF files without a server using the platform PDF renderer and Tesseract4Android. Russian and English models are bundled into each APK by the reproducible model-preparation script.
- Offline OCR supports Russian, English or both, and processes every PDF page. Page output is reflowed through the normal book converter; it does not preserve the scanned page layout or add a hidden text layer to the original PDF.
- The Android file queue limits each book to 128 MiB. Offline OCR is further bounded to 1,000 pages, 20 megapixels per rendered page and 16 Mi characters of recognized text; the native channel also rejects inputs above 256 MiB. OCR resolution remains configurable from 150 to 600 DPI.
- When a configured server is selected, the original PDF and OCR options go to that server; its OCR language catalog remains available.
- Before a local build, run `python ../../tools/prepare_android_ocr_models.py` from `mobile/flutter`. CI and tagged-release jobs run this automatically and verify the pinned model objects.
- Package version 0.4.319; web stage 4.420; Android build 4420.

## Stage 4.341 — Android interface rebuilt from the supplied two-screen mockup

- Replace the Android bottom navigation with the mockup's top Converter / Settings tabs and keep Converter selected at launch.
- Rebuild the Converter screen around a file/folder drop area, supported-file queue with format badges and per-file removal, output/profile selectors, advanced controls, and a fixed conversion action/status footer.
- Rebuild Settings into Server, Application and Conversion cards. Add server enable/disable, endpoint testing, optional API key, interface language and appearance selectors, default reader/output preferences, output-folder selection, overwrite and open-after-conversion controls.
- Use the Desktop violet brand palette instead of green Android accents.
- Persist API key and new conversion preferences in app-private settings. Send an optional key as X-API-Key on server capability and operation requests.
- Restore the persisted SAF output folder after restart. Support saving one or multiple outputs there, optional replacement of same-name files using a staged SAF rename, and opening saved results with a MIME-aware Android VIEW intent. Per-file save dialogs remain the fallback when no output folder is selected or its grant is revoked.
- Keep package version 0.4.256; synchronize the project stage to 4.341 and Android build number to 4341. GitHub Pages KFX remains disabled.
- Add Flutter widget and native API tests for the redesigned screens and optional API-key transport. CI must pass Python, Flutter analysis/unit tests, Android SAF JVM tests, emulator smoke, Desktop and Pages validation.
- Manual physical-device visual verification and provider-specific overwrite/open intent checks remain outstanding.

## Stage 4.294 — Android Russian/English localization

The native Android interface supports Russian, English and System language modes. System mode follows the device locale; the explicit choice is persisted with the conversion preferences. Reader profile names, processing presets, server controls, conversion options, file selection, EPUB audit/repair, structure preview and batch-conversion guidance use the selected language. Flutter widget tests pin the locale to avoid host-dependent test results and cover the English UI.

## Stage 4.293 — batch output folder

Batch conversion can select one destination folder through Android's Storage Access Framework and save every converted book there. If folder selection is cancelled or the directory bridge is unavailable, the client falls back to the per-file save dialog. The app removes temporary output files after transfer.

## Stage 4.292 — offline TXT and Markdown options

Offline TXT/Markdown conversion applies the selected source encoding and TXT paragraph/line handling options. Supported encodings include UTF-8/BOM, Windows-1251/1252, Latin-1 and UTF-16/32 variants. Other advanced settings that require the native conversion pipeline remain server-assisted.

## Stage 4.291 — offline EPUB resource repair

The offline EPUB audit can identify missing references in package XHTML/XML and CSS, suggest unique same-name resource matches, and list ambiguous candidates. Repair applies deterministic matches and only user-approved ambiguous choices, rebuilds the EPUB while preserving the first uncompressed `mimetype` entry, and re-audits the result before it is saved.

## Stage 4.278 — offline FB3 OPC support

The Flutter engine accepts `.fb3` and `.fb3.zip` packages offline, resolves OPC root/description/body/image relationships, preserves core book metadata and section hierarchy, and exports FB3 OPC packages with supported raster resources. Archive preflight, path/relationship validation and image bounds are enforced. The adapter does not claim complete support for every vendor-specific FB3 extension; broad corpus and device validation remain outstanding.

## Stage 4.277 — offline KEPUB package compatibility

The offline Flutter engine accepts `.kepub` and `.kepub.epub` input through the bounded EPUB 3 parser and exports KEPUB using the `.kepub.epub` extension. It retains package validation, reading order, metadata and supported resources, and wraps prose text in Kobo `koboSpan` reading-location markers. Full proprietary KEPUB features and physical Kobo firmware validation remain outside the current support claim.

## Stage 4.276 — offline RTF text conversion

The Flutter engine now imports and exports RTF text locally, including Unicode control words, Windows-1251/Windows-1252 hex escapes, paragraph and line breaks, tabs, and escaped braces/backslashes. It filters metadata/font-table/object destinations and applies a 32 MiB input cap plus a 256-level group nesting limit. This preserves text and paragraph structure, not advanced RTF styling, tables or embedded objects.

## Stage 4.274 — EPUB navigation audit parity

When connected to the native API, Android now displays navigation-integrity findings alongside the existing EPUB resource audit: internal fragments, duplicate IDs, footnote/noteref relationships, orphan notes and backlinks. The UI provides a structured summary and retains the full JSON report. Auditing is read-only; resource repairs remain explicitly approved and verified.

## Stage 4.273 — shared image-processing parity

Android now sends its existing Atkinson dithering preference to the native conversion API, so server-assisted conversions use the same optional 16-level grayscale processing as Desktop and Web. The option remains disabled by default and is applied only alongside grayscale conversion; offline Flutter processing remains available.

## Stage 4.272 — optional conversion engine parity

When connected to a self-hosted API, Android discovers the available Native / Calibre / Auto backends and exposes a persisted engine selector if more than one is installed. The selected engine is sent with each conversion request. KFX remains native-only and still requires the explicit server-side opt-in; offline Flutter conversion does not depend on Calibre.

## Stage 4.271 — offline Office image processing parity

The Flutter offline engine now optimizes embedded DOCX and ODT image resources, not only images in FB2/EPUB. Device profiles and custom image-side limits, grayscale, Atkinson dithering and JPEG quality are applied while retaining PNG output for PNG sources. Custom image size, JPEG quality, chapter split target, long-section threshold and text encoding controls match the Desktop validation ranges.

## Stage 4.270 — readable chapter split preview

Android now renders the native API chapter preview as a structured report with a chapter count, target size, per-section source boundaries, estimated size, word count and warnings for sections over the target. The device profile control also displays the effective custom image-side limit.

## Stage 4.269 — native chapter split preview

When a native server is connected, the advanced settings panel can preview the first queued book's chapter boundaries, estimated text sizes, word counts and long sections. The API uses the shared native import pipeline and does not change the source file. This is server-assisted functionality; offline conversion remains available independently.

# EInkXT Book Converter — Flutter client

This is the repository's sole native Flutter Android client; the former root-level WebView Android application has been retired. Its `pubspec.yaml` version is kept identical to the Python package and website; the `+build` suffix is derived from the current development stage. The release audit and CI fail if these values drift.

## Current bootstrap scope

- Native Flutter UI; no WebView and no hosted website.
- Offline import/export through Android's document picker.
- Implemented conversion subset: BOM-aware UTF-8/UTF-16/UTF-32 TXT, deterministic Windows-1251 fallback for legacy Cyrillic text, CommonMark/GFM-aware Markdown, bounded RTF text import/export, basic FB2, bounded EPUB 3 and KEPUB package compatibility that follows OPF spine reading order, bounded DOCX/ODT import with embedded local raster resources, native DOCX/ODT import and export with heading hierarchy, semantic nested ordered/bullet lists, composite multilevel Word numbering markers, numbering styles and per-level start values, core metadata and embedded raster images, and EPUB/FB2/HTML/XHTML import with metadata, structure, safe external hyperlinks, ordered and nested list markers with start/value/reversed numbering and decimal/alphabetic/Roman marker styles; EPUB export reconstructs semantic nested `ol`/`ul` elements, and bounded inline raster-image extraction.
- Explicit errors for formats not implemented by this mobile engine.
- FB2 import recursively preserves nested section titles and paragraph order, including parent content surrounding nested chapters. DOCX import recognizes all built-in Heading 1–9 paragraph styles as section boundaries and retains their text/content order in Markdown, FB2 and EPUB exports. Unit tests cover Windows-1251 Cyrillic, UTF-8/UTF-16/UTF-32 BOM decoding, wrapped-line reflow, Markdown structure, FB2 body isolation, EPUB metadata/spine order and chapter-boundary preservation across FB2/Markdown/EPUB exports, EPUB 3 multi-chapter output, DOCX/ODT text and metadata import, DOCX/ODT export round trips with Heading 1–9 boundary retention, Office ZIP validation, RTF Unicode/ANSI escape handling and text round trips, KEPUB compound/short extension and EPUB package round trips, HTML active-content filtering, safe EPUB/FB2/HTML hyperlink preservation, ordered/nested list marker, composite numbering, per-level numbering and alphabetic/Roman style preservation, and unsupported-format rejection.

The EPUB adapter validates the first uncompressed `mimetype` entry and its exact `application/epub+zip` declaration, reads metadata and XHTML documents in OPF spine order, retains each spine document as a separate top-level chapter, and writes separate XHTML resources with OPF spine and navigation entries. FB2 and Markdown/TXT exports retain those chapter boundaries and available chapter titles. The adapter preserves nested EPUB 3 navigation hierarchy on import and writes nested navigation entries on export. External HTTPS/mailto TOC destinations are safely ignored as non-local resources, while fragment-only links resolve against their current navigation document; no external resource is fetched. CSS styling, footnote structures, DRM and full metadata/resource relationships are not preserved as conversion content. The offline EPUB audit does inspect stylesheet and inline CSS resource references, internal fragments, duplicate IDs, footnote/noteref relationships and backlinks; missing resource paths can be repaired locally when a unique match exists or after the user selects an explicit candidate. Local raster images referenced by XHTML `img` elements are preserved when their package-local files are declared in the EPUB manifest; supported PNG/JPEG/GIF/WebP resources are retained under ZIP and image-asset limits. Every ZIP entry CRC is verified during EPUB and Office import. DOCX and ODT import as readable text with recognized heading boundaries and metadata. Native DOCX/ODT export writes interoperable OPC/ODF packages with paragraph and heading structure, line breaks, tabs, core metadata and embedded PNG/JPEG/GIF/WebP image parts with matching relationship/manifest entries, alternative text and aspect-ratio-preserving inline frames. Import resolves local package image references under the existing ZIP/resource limits, checks declared and actual media types, image signatures and dimensions, and keeps image bytes in the book model; external image targets are never fetched and unsupported images fall back to alt text. Advanced Word/ODF paragraph and character styling, bookmarks, footnotes, comments, tracked changes and complex page layout are not yet preserved. DOCX and ODT import/export now retains native ordered and bullet list structures, including nested levels, decimal/alphabetic/Roman numbering styles and explicit item start values. HTML/XHTML and EPUB list items retain ordered/unordered markers and nested indentation in Markdown-compatible text exports. HTML/XHTML and EPUB import extract metadata, map heading boundaries to sections/chapters for Markdown and EPUB output, and extract paragraphs, preformatted code blocks with preserved indentation, line breaks and validated language identifiers, including DOCX/ODT code-style imports, lists, tables, blockquotes, horizontal rules and image alt text while discarding scripts, styles, embedded objects and active content; safe HTTP/HTTPS/mailto links imported from EPUB/FB2/HTML are preserved as EPUB/FB2 anchors and Markdown links; unresolved fragment-only and relative destinations fall back to their labels, while TXT/Office outputs retain destinations as visible text; CSS is not retained; inline base64 `data:` PNG/JPEG/GIF/WebP images are preserved with media-signature, dimensions, 16-megapixel and aggregate-size validation. Relative and remote image URLs are not fetched and fall back to alt text. HTML input is limited to 32 MiB and 256 nested levels. Reader profiles now apply per-device maximum image dimensions to static PNG/JPEG assets when image preparation is enabled. Users can choose grayscale conversion, 16-level Atkinson dithering and JPEG quality. Animated GIF, WebP and APNG assets are preserved unchanged; image processing is bounded to 16 megapixels per decoded image. Transformations run locally before FB2/EPUB export.

## Stage 4.268 — EPUB repair and saved settings

The optional native API mode exposes audited ambiguous EPUB resource matches as explicit choices. The API rejects stale or unlisted candidate paths, applies unique deterministic repairs automatically, and verifies the repaired package before returning it. Android stores conversion options and output/profile selections in app-private preferences and restores them on the next launch.

## Reader profiles

The mobile profile IDs match the shared Python and browser settings: `generic`, `x4`, `xteink_x3`, `metalio_eink4` (800 × 480), `metalio_eink4_plus` (684 × 1216), `kobo_clara_bw`, `pocketbook_era`, `kindle_paperwhite` and `custom`. Generic is the initial default. Each built-in preset restores its complete image size, optimization and JPEG-quality defaults; Android conversion and preview respect both profile dimensions, while the custom profile uses a square maximum-side limit. Grayscale remains opt-in.

## Build

CI and tagged release builds use the committed `pubspec.lock` with `flutter pub get --enforce-lockfile`. They validate Flutter 3.50.3 (Dart 3.14.3), minimum Dart SDK constraint 3.14.0, JDK 17, Android Gradle Plugin 9.5.3, Gradle 9.9.4 and Kotlin Gradle Plugin 2.5.0. The mobile app uses file_picker 13.6.3, xml 7.2.0, markdown 7.4.0 and flutter_lints 6.0.0; archive 4.7.1, html 0.15.8 and image 4.13.1 remain current.


    python ../../tools/prepare_android_ocr_models.py
    flutter pub get --enforce-lockfile
    flutter analyze
    flutter test
    flutter build apk --release


## Stage 4.267 safety and batch import

- The Android document picker supports selecting multiple files in one operation. Public server URLs require HTTPS; cleartext HTTP is limited to validated local IP literals. Failed Storage Access Framework folder imports remove partial and previously cached files.

## Optional native server mode (Stage 4.266)

The Android client can connect to an explicitly configured EInkXT native FastAPI server. The URL is stored in Android app-private preferences and restored on the next launch. The client discovers the server's actual input/output catalog and upload limit from `/api/health` and `/api/formats`; it does not advertise formats the server does not expose. It can route supported offline conversions to the local Flutter engine and unsupported formats to the native server. The server mode exposes the same native conversion catalog as the self-hosted web API, including FB3, KEPUB, MOBI/AZW, AZW3/AZW8, PDF, RTF, DOCX and ODT; KFX is only offered if the server explicitly enables it. EPUB audit, deterministic repairs, user-approved ambiguous resource repairs and verification are also available through the API. Conversion preferences are persisted in Android app-private storage.

Server mode is optional: local TXT, Markdown, FB2, EPUB, HTML/XHTML, DOCX and ODT conversion remains available without a network connection. Public server URLs must use HTTPS. HTTP is accepted by the client only for loopback or private/local-network addresses. On Android, cleartext transport is enabled at the platform manifest level solely to permit these validated private-network HTTP connections; the client rejects public HTTP URLs before making a request. The server should still be protected by a firewall and should not be exposed publicly without TLS and authentication/reverse-proxy controls.


Android folder import uses the Storage Access Framework tree picker and recursively enumerates the selected tree. Traversal is capped at 32 directory levels and 1000 supported files, with 128 MiB per file and 256 MiB aggregate cached input limits. Selected files are copied into app cache for bounded processing and deleted after Flutter reads them; source documents are not modified.

### Чтение и оглавление / Reading and contents

В библиотеке откройте книгу и коснитесь центра страницы, если панель скрыта.
В оглавлении выберите главу для перехода. Вкладки сносок и иллюстраций
появляются при наличии распознанных данных. Иллюстрации можно увеличивать
двумя пальцами. Закройте панель, чтобы вернуться к той же странице.

Open a book from the library and tap the page center if the toolbar is hidden.
Choose a chapter in Contents to jump to it. Notes and illustrations appear
in separate tabs when detected. Pinch to zoom an illustration. Dismiss the
panel to keep reading at the same position.
