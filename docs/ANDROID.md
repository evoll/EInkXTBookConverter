# Android application

The repository has one Android application: the native Flutter client in `mobile/flutter/`. The former root-level `android/` WebView wrapper and its Gradle project, instrumentation tests and packaging workflow have been removed. There is no parallel legacy Android implementation.

## Current Flutter client

- Native Flutter interface; no embedded WebView and no hosted website dependency.
- Offline file import/export using Android's document picker.
- Implemented conversion subset: BOM-aware UTF-8/UTF-16/UTF-32 TXT, Windows-1251 fallback for legacy Cyrillic text, CommonMark/GFM-aware Markdown, basic FB2, a bounded EPUB 3 adapter, bounded text-oriented DOCX/ODT import, and offline HTML5/XHTML import with structural text extraction and active-content filtering.
- Unsupported formats are rejected explicitly rather than silently converted with data loss.
- Flutter Android CI runs static analysis, Dart unit tests and separate release APK builds for ARM64 (`android-arm64`) and 32-bit ARM (`android-arm`). Tagged GitHub releases publish both architecture-specific APKs with the synchronized package version in their filenames.

The TXT importer detects Unicode BOMs, uses strict UTF-8 decoding and falls back to Windows-1251 only when a BOM-less byte stream is invalid UTF-8. EPUB and Office ZIP imports preflight ZIP End of Central Directory, central-directory records and corresponding local headers before decompression. The importer enforces 10,000-entry, 64 MiB per-entry and 256 MiB aggregate declared expansion limits; validates local names, flags, methods, CRC/size declarations, data descriptors and payload boundaries; and rejects overlapping records, malformed archives, multi-disk, ZIP64 and encrypted entries. EPUB import validates the first uncompressed mimetype entry and exact application/epub+zip declaration, ZIP paths, duplicate names, entry counts and declared expanded sizes, verifies every ZIP entry CRC during import, reads package metadata and follows OPF spine order while retaining each spine document as a separate top-level chapter; EPUB export creates separate XHTML chapter resources, OPF spine entries and navigation links. FB2 and Markdown/TXT exports preserve those chapter boundaries and available chapter titles. Nested navigation hierarchy, CSS, footnotes and complete metadata/resource relationships remain incomplete. Stage 4.225 preserves manifest-declared PNG/JPEG/GIF/WebP resources and inline positions through EPUB → FB2 → EPUB conversion; FB2 binaries are imported and re-embedded in generated EPUB packages, while text exports use image alt text. Stage 4.226 preserves core EPUB/FB2 identifier, description, publisher, subjects, date and rights metadata across the same conversion path. Stage 4.227 imports corresponding metadata fields from HTML, DOCX and ODT sources, including repeated subject/keyword entries. Stage 4.231 applies reader-specific maximum image dimensions, optional grayscale conversion, 16-level Atkinson dithering and JPEG quality to static PNG/JPEG assets; animated GIF, WebP and APNG remain untouched, and decoding is capped at 16 megapixels. External, unsafe, missing and unsupported image resources are not fetched. Wrapped text lines are joined within blank-line-delimited paragraphs. Markdown import parses headings, paragraphs, nested lists, blockquotes, fenced code blocks and tables into book text, retains image alternative text without fetching remote images, and keeps nested list items separate; Markdown-to-Markdown preserves source markup. FB2 import reads title/author from title-info, recursively retains nested section titles and paragraph order; DOCX import retains built-in Heading 1–9 section boundaries and their reading order, and extracts content from the main body while excluding annotations and named notes bodies. Batch conversion reports per-file failures and continues with subsequent books. The Flutter converter is an incremental mobile port, not yet feature-equivalent to the Python desktop and browser engines. KEPUB, MOBI/AZW/KFX, PDF, RTF, image processing, advanced layout, complete metadata, nested navigation, links and footnote preservation remain outstanding mobile work. DOCX/ODT support currently extracts text, chapter headings and selected metadata; advanced formatting and embedded resources are not preserved. HTML/XHTML import extracts title/author/language, maps heading boundaries to sections/chapters for Markdown and EPUB output, and extracts paragraphs, blockquotes, preformatted text, nested lists, table rows and image alt text; it discards active subtrees, rejects HTML larger than 32 MiB and DOM nesting deeper than 256 levels, and does not preserve styles, links or image bytes.

## DOCX numbering fidelity

Flutter DOCX import now resolves composite Word `w:lvlText` placeholders (`%1`–`%9`) against the correct ancestor/current list counters and per-level numbering formats. Decimal, zero-padded decimal, alphabetic and Roman components are formatted independently, preserving compound markers such as `1.a)` and `2.b)` in text exports.

## Build

From `mobile/flutter/`:

```bash
flutter pub get
flutter analyze
flutter test
flutter build apk --release --target-platform android-arm64
flutter build apk --release --target-platform android-arm
```

The version and build number are synchronized with the Python package and website manifest by `tools/audit_web_version.py`. CI and tagged release artifacts are named `EInkXTBookConverter-<version>-android-arm64.apk` and `EInkXTBookConverter-<version>-android-arm.apk`. The release workflow always signs APKs. If all four GitHub Actions secrets (`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`) are configured, it uses the production PKCS#12 signing key; otherwise it uses the Gradle debug key for installable CI validation builds. Tagged releases include a universal APK as well as ARM64 and ARMv7 APKs. The universal APK is checked with `apksigner`, its application ID and ABI payloads are inspected, and CI installs and launches it in an Android emulator. Production distribution must use the private release keystore consistently; do not switch signing keys after distributing an APK. The project signing-key archive contains the PKCS#12 keystore, alias and credentials. To enable it in GitHub Actions, add the four repository secrets above under Settings → Secrets and variables → Actions. Set `ANDROID_KEYSTORE_BASE64` to the one-line Base64 encoding of the `.p12` file (`base64 -w0 einkxt-release-upload.p12` on Linux/macOS, or `[Convert]::ToBase64String([IO.File]::ReadAllBytes('einkxt-release-upload.p12'))` in PowerShell); copy the other three values from `SIGNING-CREDENTIALS.txt`. Never commit the keystore, passwords or Base64 payload to the repository.

## Release criteria

Before claiming mobile feature parity, the Flutter engine must implement the documented format matrix and pass cross-format round-trip, security and physical-device tests. The release process must include production signing, offline dependency auditing, ARM device coverage and reproducible artifact checks.


## Optional native server mode (Stage 4.266)

The Android app can connect to an explicitly configured self-hosted EInkXT FastAPI server. It discovers the server's advertised input/output formats and upload limit rather than assuming that every Desktop feature is installed. Supported server outputs include FB2/FB3, EPUB 2/3, KEPUB, MOBI/AZW, AZW3/AZW8, PDF, RTF, DOCX and ODT; KFX is shown only when the server's opt-in feature flag is enabled. The client supports native conversion plus EPUB audit, deterministic resource repair and CRC/resource verification. Server URLs are stored in app-private preferences. Public URLs require HTTPS; HTTP is accepted only for loopback and private LAN addresses. Offline Flutter conversion remains available for its existing format subset.

This provides functional access to the shared native backend without embedding Python or claiming that GitHub Pages can host a Python service. Full server-backed parity requires a running self-hosted API; the static GitHub Pages site itself remains browser-only and KFX-disabled.


Android folder import uses the Storage Access Framework tree picker and recursively enumerates the selected tree. Traversal is capped at 32 directory levels and 1000 supported files, with 128 MiB per file and 256 MiB aggregate cached input limits. Selected files are copied into app cache for bounded processing and deleted after Flutter reads them; source documents are not modified.
