## Installation

Native FictionBook support includes plain FB2, ZIP-compressed FB2 (.fb2.zip / .fbz), FB3 packages (.fb3) and FB3 ZIP wrappers (.fb3.zip). The FB3 adapter reads and writes OPC-based packages with metadata, text and linked image resources; relationship targets are resolved relative to their source parts and nested FB3 wrappers are depth-limited, and malformed or ambiguous OPC relationship sets are rejected.

The headless conversion engine does not require Qt:

```bash
python -m pip install "einkxt-book-converter"
einkxt-book-converter input.epub output.fb2
```

Install the cross-platform desktop interface with the `desktop` extra:

```bash
python -m pip install "einkxt-book-converter[desktop]"
einkxt-book-converter-desktop
```

Run the optional self-hosted native API (not required by GitHub Pages):

```bash
python -m pip install "einkxt-book-converter[web]"
einkxt-book-converter-server
```

The API listens on `127.0.0.1:8000` by default. Configure `EINKXT_HOST`, `EINKXT_PORT` and `EINKXT_MAX_UPLOAD_MB` as needed. When the web UI is served by this application, it detects the same-origin API and automatically performs supported conversions on your own server; unsupported routes continue through the local browser engine. GitHub Pages cannot host a Python API, so its edition uses local browser conversion and never requires a third-party conversion server.

Docker deployment:

```bash
docker compose up --build -d
```

For development and tests:

```bash
python -m pip install -e ".[desktop,test]"
python -m pytest
```

## Android signing

Debug and production APK signing use separate PKCS#12 keystores. See [docs/ANDROID_SIGNING.md](docs/ANDROID_SIGNING.md) for the GitHub Actions secret names, certificate fingerprints, CI checks and key-rotation guidance.

# EInkXT Book Converter

Own ebook conversion engine with format-aware import/export, conservative markup cleanup, and book-structure repair.

**Project status: active development, version 0.4.201 (Stages 4.98–4.243).** The Python package, web build metadata and Flutter app are synchronized to version 0.4.201; the Flutter Android build number is 4243. Stage 4.243 upgrades the Android build toolchain to Gradle 9.9.3 and Android Gradle Plugin 9.5.0 while retaining the Kotlin Gradle plugin 2.4.10 required by the current AGP/Flutter compatibility matrix, and replaces the emulator smoke script with action-managed device boot plus single-line install/launch checks. Stage 4.242 accepts heading-only DOCX and ODT documents. Stage 4.241 runs Android installation and launch verification on a hardware-accelerated macOS runner. Stage 4.240 adds native Flutter DOCX and ODT export with valid OPC/ODF ZIP packages, heading hierarchy, paragraphs, line breaks, tabs, metadata and image alternative text; DOCX and ODT are now selectable mobile output formats. Stage 4.239 pins the known debug and release SHA-256 certificate fingerprints in CI, rejecting unexpected signing identities even when a keystore secret is populated. Stage 4.238 makes production signing mandatory for tagged Android releases and verifies the release certificate on ARM64, ARMv7 and universal APKs before publication. Stage 4.237 builds a separate debug APK and verifies its dedicated PKCS#12 debug certificate; release APKs retain independent production signing and certificate verification. Stage 4.236 verifies the SHA-256 signing-certificate fingerprint of the ARM64, ARMv7 and universal APKs against the configured PKCS#12 production keystore, preventing a successful build from silently shipping an APK signed with the fallback debug key. Stage 4.235 synchronizes all six built-in reader profiles and their image defaults across Desktop, browser and Android, corrects the Android launcher icon, and adds a signed universal APK with emulator installation verification. Stage 4.234 fixes the desktop window geometry: it starts maximized, keeps the queue/settings splitter and footer in stable positions whether advanced settings are expanded or collapsed, and reserves a scrollable advanced-settings viewport so the status and Convert button do not jump. All previously bilingual duplicate settings labels and options now switch to a single Russian or English label. Stage 4.233 extends Markdown semantic round-trip coverage to mixed nested blockquotes and lists, including blockquotes and nested ordered/unordered lists inside list items. Stage 4.232 adds a draggable vertical splitter between the book queue and conversion controls, keeps the full advanced settings form inside a vertical scroll area, and localizes the language label and automatic option without duplicated bilingual text. Stage 4.231 adds working device-aware image preparation to the native Flutter app: per-reader maximum image dimensions, JPEG quality control, optional grayscale and 16-level Atkinson dithering for static PNG/JPEG assets, while animated GIF/WebP/APNG resources remain untouched. Stage 4.230 fixes the browser Universal profile so selecting it restores the complete generic defaults instead of retaining the previous reader profile values, and corrects release workflow shell escaping that previously blocked GitHub Release publication. Stage 4.229 restores the complete desktop Generic/Universal image profile (optimization off, 1200 px, JPEG quality 84, color output) when switching from a device-specific profile; X4/X3 restore their own complete optimization defaults and Custom retains manual values. Stage 4.228 standardizes versioned desktop installer filenames and adds Windows x64 setup/portable assets, macOS Apple Silicon/Intel DMG and PKG installers, Linux x64/ARM64 DEB/RPM/self-installing RUN packages, and separate ARM64/32-bit ARM Android APKs to tagged GitHub releases. Stage 4.227 imports description, publisher, subjects, identifier, date and rights metadata from HTML, DOCX and ODT into the mobile book model, complementing the EPUB/FB2 metadata round-trip added in Stage 4.226. Stage 4.225 preserves manifest-declared PNG/JPEG/GIF/WebP assets and their inline positions when converting EPUB to FB2, embeds the images as FB2 binaries, imports those binaries back into the mobile book model, and re-embeds them in EPUB output. Plain-text exports use image alternative text; external, unsafe and unsupported image references are not fetched. Stage 4.224 validates each ZIP local header against its central-directory entry, checks local filenames, compression metadata, CRC/size declarations and data-descriptor values, bounds payload offsets before decompression, and rejects overlapping entry ranges. Stage 4.223 preflights ZIP central-directory declarations before decompression in the Flutter EPUB and Office importers, enforcing entry, per-file and aggregate expansion limits before archive inflation. Stage 4.222 accepts valid external EPUB navigation destinations without treating them as local package paths and resolves fragment-only TOC links against the current navigation document; regression fixtures cover HTTPS, mailto and fragment-only entries. Stage 4.221 adds end-to-end regression coverage for nested EPUB 3 navigation hierarchy round trips in the native Flutter adapter. Stage 4.217 preserves all built-in DOCX Heading 1–9 boundaries and section content order across Markdown, FB2 and EPUB exports. Stage 4.216 recursively preserves nested FB2 sections and the exact reading order of parent and child content across Markdown, FB2 and EPUB exports. Stage 4.215 maps HTML heading boundaries to book sections, Markdown headings and EPUB spine chapters with navigation entries. Stage 4.214 adds offline HTML/XHTML import with metadata, structural text extraction and active-content filtering. Stage 4.213 adds removable selected-book rows and a clear-selection action to the native Flutter app, with widget regression coverage. Stage 4.201 fixes the actual alignment defect: the global .hero p rule imposed max-width:480px on the conversion helper, so the text was centered inside a narrow left-anchored box. The helper now spans the full panel width. Stage 4.202 removes the inherited 480px width cap from both conversion guidance and engine-status rows, and restores the original label / format selector / convert-button grid columns after a duplicate rule had shifted the controls. Stage 4.203 improves native Flutter TXT decoding with BOM-aware Unicode support and Windows-1251 fallback. Stage 4.204 isolates FB2 main-body content and makes mobile batch conversion resilient. Stage 4.205 adds CommonMark/GFM-aware Markdown import, retaining headings, lists, quotes, code blocks, links, images' alt text and table rows; Markdown-to-Markdown conversion preserves original markup. The latest development work removes the retired Android WebView application and corrects browser conversion-panel alignment, adds native DOCX export with multi-value authors, subjects and identifiers plus publisher/series metadata round trips and preserves ODT inline styles plus DOCX tab/line-break controls, preserves intentional empty RTF paragraphs alongside strict native and browser RTF hyperlink-target validation and native ODT/RTF output for desktop and self-hosted web conversion, preserves DOCX and ODT bookmarks and internal links, retains RTF paragraph structure, and hardens Office ZIP parsing against traversal and decompression bombs; Stage 4.196 passed Python, browser integration, Pages deployment and Flutter Android CI (run 47181677000 and companion runs). Stage 4.107 makes the browser chapter splitter honor its configured target size at existing heading boundaries. Stage 4.108 fixes Unicode-aware chapter word counting and adds Russian browser coverage; CI run 46767774183 passed. Stage 4.149 restricts navigation repair to audited missing fragments and encodes repaired IDs as URI fragments. Stage 4.150 flags links to duplicate IDs as ambiguous and prevents those IDs from being repair targets. Stage 4.151 adds read-only chapter split proposals at existing heading boundaries, with segment estimates and manual-review warnings when no safe boundary exists. Stage 4.152 adds transitive EPUB resource reachability through content links and nested CSS dependencies, plus a read-only prune preview and explicit-approval-only removal. Stage 4.153 exposes conservative CSS/content missing-resource repair proposals in cleanup and CLI analysis without applying them. Stage 4.154 hardens native repair approvals against stale or arbitrary mappings. Stage 4.155 extends browser EPUB audits to CSS @import dependencies and restricts repairs to exact audited references in their source documents, preserving unrelated text and markup. Stage 4.156 adds explicit candidate selection for ambiguous resource repairs in both Desktop and the browser; selected destinations are revalidated against the latest audit before any changes are written. Stage 4.157 adds native regression coverage for explicit ambiguous CSS and content repairs, including rejection of unapproved destinations. Stage 4.158 brings inline CSS style-attribute resource references into the same audited, approval-bound repair flow in native and browser engines. Stage 4.159 extends the same workflow to responsive image srcset candidates, preserving data URLs, descriptors and untouched alternatives. Stage 4.160 corrects the browser audit fixture's unique-versus-ambiguous counts; Stage 4.161 fixes srcset whitespace tokenization so each candidate is audited and repaired independently. Stage 4.162 adds read-only footnote/noteref/backlink integrity checks, including orphan notes and broken or missing backlinks. Stage 4.163 surfaces all navigation integrity findings in the Desktop EPUB audit and raises its warning state for navigation defects. Stage 4.164 brings footnote/noteref/backlink integrity checks to the GitHub Pages audit, including orphan notes, missing backlinks and links to the wrong noteref ID. Stage 4.167 adds an Android emulator runtime conversion test that converts a local TXT fixture to FB2 inside WebView and verifies the exported book content. Stage 4.168 adds release APK packaging alongside the debug APK. Stage 4.169 adds optional keystore-backed signing for Android release APK artifacts; without all four signing secrets, CI keeps the outputs explicitly unsigned. Stage 4.170 stages Android APK files as flat, clearly named release assets so GitHub's release publisher and checksum generator include the APK rather than silently skipping nested artifact paths. Stage 4.171 gates tagged Android releases on the API 35 WebView conversion smoke test. Stage 4.172 temporarily made Android packaging APK-only; Stage 4.173 restores optional manual AAB generation while routine CI and tagged releases remain APK-only. Stage 4.174 exposes machine-readable web version and stage metadata and validates it during Pages builds. The latest public release is [`v0.4.191`](https://github.com/evoll/EInkXTBookConverter/releases/tag/v0.4.191); the current development branch targets Python 3.15.2. PDF imports prefer bundled same-origin PDF.js assets and use the pinned 6.5.438 CDN runtime only when generated vendor assets are absent (for example, wheel installs); PDF document bytes remain in the browser. The Python package, web build metadata and Flutter app are synchronized to version 0.4.200; the Flutter Android build number is 4242. Stage 4.242 accepts heading-only DOCX and ODT documents. Stage 4.241 runs Android installation and launch verification on a hardware-accelerated macOS runner. Stage 4.240 adds native Flutter DOCX and ODT export with valid OPC/ODF ZIP packages, heading hierarchy, paragraphs, line breaks, tabs, metadata and image alternative text; DOCX and ODT are now selectable mobile output formats. Stage 4.239 pins the known debug and release SHA-256 certificate fingerprints in CI, rejecting unexpected signing identities even when a keystore secret is populated. Stage 4.238 makes production signing mandatory for tagged Android releases and verifies the release certificate on ARM64, ARMv7 and universal APKs before publication. Stage 4.237 builds a separate debug APK and verifies its dedicated PKCS#12 debug certificate; release APKs retain independent production signing and certificate verification. Stage 4.236 verifies the SHA-256 signing-certificate fingerprint of the ARM64, ARMv7 and universal APKs against the configured PKCS#12 production keystore, preventing a successful build from silently shipping an APK signed with the fallback debug key. Stage 4.235 synchronizes all six built-in reader profiles and their image defaults across Desktop, browser and Android, corrects the Android launcher icon, and adds a signed universal APK with emulator installation verification. Stage 4.234 fixes the desktop window geometry: it starts maximized, keeps the queue/settings splitter and footer in stable positions whether advanced settings are expanded or collapsed, and reserves a scrollable advanced-settings viewport so the status and Convert button do not jump. All previously bilingual duplicate settings labels and options now switch to a single Russian or English label. Stage 4.233 extends Markdown semantic round-trip coverage to mixed nested blockquotes and lists, including blockquotes and nested ordered/unordered lists inside list items. Stage 4.232 adds a draggable vertical splitter between the book queue and conversion controls, keeps the full advanced settings form inside a vertical scroll area, and localizes the language label and automatic option without duplicated bilingual text. Stage 4.231 adds working device-aware image preparation to the native Flutter app: per-reader maximum image dimensions, JPEG quality control, optional grayscale and 16-level Atkinson dithering for static PNG/JPEG assets, while animated GIF/WebP/APNG resources remain untouched. Stage 4.230 fixes the browser Universal profile so selecting it restores the complete generic defaults instead of retaining the previous reader profile values, and corrects release workflow shell escaping that previously blocked GitHub Release publication. Stage 4.229 restores the complete desktop Generic/Universal image profile (optimization off, 1200 px, JPEG quality 84, color output) when switching from a device-specific profile; X4/X3 restore their own complete optimization defaults and Custom retains manual values. Stage 4.228 standardizes versioned desktop installer filenames and adds Windows x64 setup/portable assets, macOS Apple Silicon/Intel DMG and PKG installers, Linux x64/ARM64 DEB/RPM/self-installing RUN packages, and separate ARM64/32-bit ARM Android APKs to tagged GitHub releases. Stage 4.227 imports description, publisher, subjects, identifier, date and rights metadata from HTML, DOCX and ODT into the mobile book model, complementing the EPUB/FB2 metadata round-trip added in Stage 4.226. Stage 4.225 preserves manifest-declared PNG/JPEG/GIF/WebP assets and their inline positions when converting EPUB to FB2, embeds the images as FB2 binaries, imports those binaries back into the mobile book model, and re-embeds them in EPUB output. Plain-text exports use image alternative text; external, unsafe and unsupported image references are not fetched. Stage 4.224 validates each ZIP local header against its central-directory entry, checks local filenames, compression metadata, CRC/size declarations and data-descriptor values, bounds payload offsets before decompression, and rejects overlapping entry ranges. Stage 4.223 preflights ZIP central-directory declarations before decompression in the Flutter EPUB and Office importers, enforcing entry, per-file and aggregate expansion limits before archive inflation. Stage 4.222 accepts valid external EPUB navigation destinations without treating them as local package paths and resolves fragment-only TOC links against the current navigation document; regression fixtures cover HTTPS, mailto and fragment-only entries. Stage 4.221 adds end-to-end regression coverage for nested EPUB 3 navigation hierarchy round trips in the native Flutter adapter. Stage 4.217 preserves all built-in DOCX Heading 1–9 boundaries and section content order across Markdown, FB2 and EPUB exports. Stage 4.216 recursively preserves nested FB2 sections and the exact reading order of parent and child content across Markdown, FB2 and EPUB exports. Stage 4.215 maps HTML heading boundaries to book sections, Markdown headings and EPUB spine chapters with navigation entries. Stage 4.214 adds offline HTML/XHTML import with metadata, structural text extraction and active-content filtering. Stage 4.213 adds removable selected-book rows and a clear-selection action to the native Flutter app, with widget regression coverage. Stage 4.201 fixes the actual alignment defect: the global .hero p rule imposed max-width:480px on the conversion helper, so the text was centered inside a narrow left-anchored box. The helper now spans the full panel width. Stage 4.202 removes the inherited 480px width cap from both conversion guidance and engine-status rows, and restores the original label / format selector / convert-button grid columns after a duplicate rule had shifted the controls. Stage 4.203 improves native Flutter TXT decoding with BOM-aware Unicode support and Windows-1251 fallback. Stage 4.204 isolates FB2 main-body content and makes mobile batch conversion resilient. Stage 4.205 adds CommonMark/GFM-aware Markdown import, retaining headings, lists, quotes, code blocks, links, images' alt text and table rows; Markdown-to-Markdown conversion preserves original markup. The latest development work removes the retired Android WebView application and corrects browser conversion-panel alignment, adds native DOCX export with multi-value authors, subjects and identifiers plus publisher/series metadata round trips and preserves ODT inline styles plus DOCX tab/line-break controls, preserves intentional empty RTF paragraphs alongside strict native and browser RTF hyperlink-target validation and native ODT/RTF output for desktop and self-hosted web conversion, preserves DOCX and ODT bookmarks and internal links, retains RTF paragraph structure, and hardens Office ZIP parsing against traversal and decompression bombs; Stage 4.196 passed Python, browser integration, Pages deployment and Flutter Android CI (run 47181677000 and companion runs). Stage 4.107 makes the browser chapter splitter honor its configured target size at existing heading boundaries. Stage 4.108 fixes Unicode-aware chapter word counting and adds Russian browser coverage; CI run 46767774183 passed. Stage 4.149 restricts navigation repair to audited missing fragments and encodes repaired IDs as URI fragments. Stage 4.150 flags links to duplicate IDs as ambiguous and prevents those IDs from being repair targets. Stage 4.151 adds read-only chapter split proposals at existing heading boundaries, with segment estimates and manual-review warnings when no safe boundary exists. Stage 4.152 adds transitive EPUB resource reachability through content links and nested CSS dependencies, plus a read-only prune preview and explicit-approval-only removal. Stage 4.153 exposes conservative CSS/content missing-resource repair proposals in cleanup and CLI analysis without applying them. Stage 4.154 hardens native repair approvals against stale or arbitrary mappings. Stage 4.155 extends browser EPUB audits to CSS @import dependencies and restricts repairs to exact audited references in their source documents, preserving unrelated text and markup. Stage 4.156 adds explicit candidate selection for ambiguous resource repairs in both Desktop and the browser; selected destinations are revalidated against the latest audit before any changes are written. Stage 4.157 adds native regression coverage for explicit ambiguous CSS and content repairs, including rejection of unapproved destinations. Stage 4.158 brings inline CSS style-attribute resource references into the same audited, approval-bound repair flow in native and browser engines. Stage 4.159 extends the same workflow to responsive image srcset candidates, preserving data URLs, descriptors and untouched alternatives. Stage 4.160 corrects the browser audit fixture's unique-versus-ambiguous counts; Stage 4.161 fixes srcset whitespace tokenization so each candidate is audited and repaired independently. Stage 4.162 adds read-only footnote/noteref/backlink integrity checks, including orphan notes and broken or missing backlinks. Stage 4.163 surfaces all navigation integrity findings in the Desktop EPUB audit and raises its warning state for navigation defects. Stage 4.164 brings footnote/noteref/backlink integrity checks to the GitHub Pages audit, including orphan notes, missing backlinks and links to the wrong noteref ID. Stage 4.167 adds an Android emulator runtime conversion test that converts a local TXT fixture to FB2 inside WebView and verifies the exported book content. Stage 4.168 adds release APK packaging alongside the debug APK. Stage 4.169 adds optional keystore-backed signing for Android release APK artifacts; without all four signing secrets, CI keeps the outputs explicitly unsigned. Stage 4.170 stages Android APK files as flat, clearly named release assets so GitHub's release publisher and checksum generator include the APK rather than silently skipping nested artifact paths. Stage 4.171 gates tagged Android releases on the API 35 WebView conversion smoke test. Stage 4.172 temporarily made Android packaging APK-only; Stage 4.173 restores optional manual AAB generation while routine CI and tagged releases remain APK-only. Stage 4.174 exposes machine-readable web version and stage metadata and validates it during Pages builds. The latest public release is [`v0.4.191`](https://github.com/evoll/EInkXTBookConverter/releases/tag/v0.4.191); the current development branch targets Python 3.15.2. PDF imports prefer bundled same-origin PDF.js assets and use the pinned 6.5.438 CDN runtime only when generated vendor assets are absent (for example, wheel installs); PDF document bytes remain in the browser.

Target formats: FB2, EPUB 2/3, KEPUB, AZW3, AZW8/KFX, PDF, TXT, Markdown, native DOCX, ODT and RTF. Native PDF support currently extracts selectable text and creates reflowed PDFs; it does not OCR scans or preserve fixed page layout. DRM-protected files are not supported.

## Architecture

- `book_model.py` — format-neutral metadata, semantic content nodes, resources and diagnostics.
- `importers/` and `exporters/` — native format adapters, including semantic DOCX, ODT and RTF writers.
- `engine/` — native transformations and conversion orchestration.
- `conversion/calibre.py` — optional Calibre backend only; it is not the primary engine.
- `conversion/dispatcher.py` — selects native conversion first and permits explicit Calibre fallback.
- `src/einkxt_book_converter/ui/` — cross-platform PySide6 desktop application.
- `web/` — static GitHub Pages browser converter. Inputs include EPUB/KEPUB, FB2, unencrypted MOBI6 and compatible AZW, standalone KF8/AZW3/AZW8, TXT, Markdown, HTML/XHTML, DOCX, ODT, RTF and selectable-text PDF. Outputs include EPUB 2/3, KEPUB, FB2, TXT, Markdown, MOBI6, compatible AZW, basic standalone KF8/AZW3/AZW8, HTML, DOCX, ODT, RTF and image-page PDF. EPUB audit, deterministic resource repair and CRC verification run locally; books are not uploaded and no conversion API is required. Browser KFX routes remain disabled; native KFX support is an optional backend for supported DRM-free containers. Browser PDF import does not perform OCR; browser PDF export is rasterized, not searchable or reflowable.

Native DOCX output writes an Office Open XML package with core metadata,
headings, inline formatting, tabs and line breaks, validated hyperlinks and
bookmarks, nested lists, tables and embedded images. It is a semantic DOCX
subset; tracked changes, comments, footnotes/endnotes, fields, headers/footers,
embedded fonts and advanced section/page layout are not guaranteed to survive.

## Native support in Stage 2.1

- FB2 ↔ FB2: native XML import/export.
- FB2 → EPUB 3 and EPUB 2: native package generation. Generated FB2 output is regression-validated against the bundled FictionBook 2.1 XSD, including metadata, native TXT/EPUB routes, root stylesheet ordering, nested lists/task states, tables, horizontal rules, blockquotes, footnotes and common XHTML div/pre/br blocks. Link titles and footnote IDs/types are round-trip tested.
- EPUB 2/3 → FB2 and EPUB 2/3: native ZIP/container, OPF, manifest/spine, XHTML and navigation parsing; imported TOC labels and hierarchy are retained when their targets map to spine documents. Relative links between spine documents are remapped after chapter filenames change, and links to non-spine XHTML resources are retained as package resources.
- EPUB path handling normalizes percent-encoded paths and rejects duplicate/colliding manifest resources, duplicate ZIP members, unsafe ZIP paths, encrypted members, unsupported compression methods and excessive archive sizes/member counts. Active XHTML/SVG content, script resources, unsafe URLs and CSS directives are sanitized on import.
- EPUB output contains an OCF container, OPF package, XHTML content, CSS, EPUB 3 Navigation Document or EPUB 2 NCX. Package extensions, non-core metadata, core metadata IDs, the package unique identifier, spine attributes and resource manifest properties/fallbacks are retained where compatible with regenerated fields.
- FB2 title/subtitle, empty-line, emphasis, strike-through and image semantics use round-trip markers where EPUB has no direct equivalent.
- Embedded FB2 image binaries are transferred into EPUB resources and re-embedded when converting back to FB2.
- Native conversions are reparsed and checked for body/section structure before success. Original EPUB 3 Navigation Document and EPUB 2 NCX entries are imported into a standalone TOC model and reused when their targets remain in the output spine.

EPUB 3 is the default `.epub` output. `.epub2` requests EPUB 2. KEPUB output now creates an EPUB 3 package with Kobo reading-location spans (`koboSpan`) and `.kepub.epub` naming. This is a practical Kobo-optimized reflowable output, not a claim of complete vendor-specific KEPUB conformance or real-device validation. PDF has native selectable-text import and reflowed export, with no OCR or fixed-layout preservation. Native MOBI6 import supports unencrypted PalmDOC stored, PalmDOC LZ77 and HUFF/CDIC text compression; native MOBI6 export writes uncompressed PalmDOC text records, common EXTH metadata, recognized image records and cover data. MOBI6 is available as a native desktop output. Native standalone KF8/AZW3 import reconstructs primary XHTML sections, resolves recognized image embeds, and preserves NCX navigation. Native AZW3/AZW8 export now writes a basic standalone KF8 package with XHTML, metadata, NCX, and recognized images. Native MOBI/KF8 import now recognizes dual-format combo files through EXTH 121 and the BOUNDARY record. Full Kindle fonts/resource fidelity remains unsupported. Native KFX support is limited to readable DRM-free monolithic CONT containers through ebook-rs; encrypted KFX, KFX-ZIP packages, Kindle in Motion and specialized notebook variants are unsupported. TXT and Markdown have native import/export, with documented limitations in round-trip fidelity. Calibre remains optional for routes it supports.

## Requirements

- Python 3.15.2 or newer
- PySide6 for the desktop UI
- Desktop and web extras install the optional MIT-licensed `ebook-rs` extension for KFX. For CLI-only installs, use `python -m pip install .[kfx]`.
- Calibre remains optional and is only needed when the user selects its backend for a route not yet supported natively.

## Run from source

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e ".[desktop,web]"
python -m einkxt_book_converter
```

CLI:

```bash
# Native FB2 → EPUB 3
einkxt-book-converter input.fb2 output.epub

# Native EPUB 2 → FB2
einkxt-book-converter input.epub2 output.fb2

# Optional Calibre compatibility backend for other formats
einkxt-book-converter input.azw3 output.epub --backend calibre
```

## Android application

The native Flutter client in `mobile/flutter/` is the repository's only Android application. CI builds separate ARM64 and 32-bit ARM release APKs named `EInkXTBookConverter-<version>-android-arm64.apk` and `EInkXTBookConverter-<version>-android-arm.apk`; both are attached to tagged GitHub releases. The retired root-level WebView/Gradle wrapper and its duplicate build pipeline have been removed. Flutter CI runs analysis, unit tests and both architecture-specific release builds; the current converter supports offline TXT, Markdown, HTML/XHTML, FB2, EPUB 3, DOCX and ODT, with documented mobile fidelity limits. Broader format parity with desktop and browser remains in development. See [Flutter Android build and migration status](docs/ANDROID.md) and [the Flutter client](mobile/flutter/README.md).

## Desktop release builds

CI creates standalone Windows, Linux and macOS desktop bundles and smoke-tests each executable. CI artifact labels include the synchronized package version and target architecture. A tagged release workflow checks that the tag matches the package version, rebuilds all platforms and publishes versioned installers and portable archives with a source archive and SHA-256 checksums.

## Standalone desktop bundles

The CI workflow builds and smoke-launches standalone desktop bundles for Windows, Linux and macOS. Tagged releases use these versioned names: Windows `EInkXTBookConverter-<version>-win-x64.exe` and `...-win-x64-portable.zip`; macOS `...-osx-<arch>.dmg` and `...-osx-<arch>.pkg`; Linux `...-linux-<arch>.deb`, `.rpm` and `.run`. Android releases include `...-android-arm64.apk` and `...-android-arm.apk`. CI artifacts are similarly versioned and architecture-specific. Bundles include the Qt runtime; Calibre remains an optional external backend.

A tagged release is published when a `vX.Y.Z` tag matches the package version in `pyproject.toml`. Each release includes platform bundles, a source ZIP and `SHA256SUMS.txt`. The latest published release is [v0.4.188](https://github.com/evoll/EInkXTBookConverter/releases/tag/v0.4.188), with Windows x64, macOS Intel/Apple Silicon, Linux x64/ARM64 and Android ARM/ARM64 packages.

See [Stage 4.53 packaging details](docs/STAGE_4_53.md) and [Stage 4.54 native PDF details](docs/STAGE_4_54.md). For KEPUB integrity validation, see [Stage 4.81](docs/STAGE_4_81.md); for atomic conversion output and round-trip text verification, see [Stage 4.82](docs/STAGE_4_82.md).

## Tests

```bash
python -m pytest
```

After the Python, browser-integration and Markdown-conformance jobs all pass, GitHub Actions creates a source checkpoint ZIP artifact for that commit (90-day retention).

The FB2 integration test can be run against a real file:

```bash
EINKXT_FB2_FIXTURE=/path/to/book.fb2 python -m pytest tests/test_native_fb2.py -q
```

## Safety

- Source files are never overwritten.
- Native transformations are conservative and format-aware.
- Imported EPUB navigation and package metadata are preserved when the target format can represent them; unsupported metadata is reported or retained in model properties rather than silently treated as fully portable.
- Unsupported native routes fail explicitly instead of silently invoking Calibre.
- Calibre is an optional backend and must be selected (`--backend calibre`) or requested via `auto`.

### EPUB resource audit (Stage 3.1)

`--analyze` now checks preserved CSS `url(...)` and `@import` references against package resources and reports missing targets. This audit is conservative and non-destructive; it does not invent replacement paths or remove CSS.

### E-Ink image optimization (Stage 3.3)

Optional image processing is available through `engine.eink_optimize.optimize_image` and `optimize_document_images`. Install Pillow to enable raster processing (`pip install Pillow`). Current device presets are `generic`, the unified `x4` profile for X4 Classic/X4 Pro, `xteink_x3` (792×528), and `custom`; the obsolete `x4_classic`, `x4_pro`, and `crosspoint` values are accepted only as compatibility aliases and migrated to `x4`. Resizing preserves aspect ratio, alpha images remain PNG, and SVG/GIF are passed through unchanged. The web and desktop interfaces support Russian and English; language can be selected manually or follow the operating-system/browser language by default. GitHub Pages conversion and EPUB audit/repair run locally in the browser and do not upload source books.

### Native MOBI 6 import (Stage 3.4)

The native importer accepts unencrypted PalmDOC/MOBI6 files using compression 1 or 2 and can convert their text/metadata to FB2 or EPUB without Calibre. DRM-encrypted files, KF8/AZW3, record-indexed MOBI images/cover and embedded fonts are not currently imported. Use Calibre as an optional fallback for those books.

### Flexible conversion settings

The shared `ConversionOptions` model defines and validates native conversion settings. Desktop settings are saved with Qt `QSettings`; browser settings are saved in `localStorage`. Both editions expose device image profiles, image optimization, chapter splitting, TXT decoding/paragraph controls and PDF page size where supported, and support Russian/English with automatic system/browser language selection or manual override. The GitHub Pages edition does not post files to `/api/convert`: source books remain in browser memory and generated files are downloaded directly.

### Structure analysis API (Stage 3.8)

The engine provides a non-mutating structural review:

```python
from einkxt_book_converter.engine.structure_audit import analyze_book_structure, preview_structure

report = analyze_book_structure(book, long_section_words=5000, split_target_words=3500)
outline = preview_structure(book)
```

`report.issues` contains heading checks and long-section warnings; `report.split_proposals` proposes review points for oversized nodes. Proposals are informational: the engine does not split or rewrite chapters automatically. The API is not yet wired to desktop/web controls.

### Native TXT and Markdown input (Stages 3.11–4.1)
Plain text (`.txt`) and Markdown (`.md`, `.markdown`) are imported natively. Markdown parsing uses `markdown-it-py` with CommonMark rules and GFM tables/strikethrough, plus converter rules for GFM task lists, autolink literals (URLs, `www` hosts, email), and the GFM raw-HTML tag filter. Nested lists, reference links, escaping, code blocks, blockquotes, headings and inline nesting are handled by the parser. Raw HTML is retained except for GFM-disallowed tags, which are represented as text. The importer maps parsed HTML to `BookDocument` semantic nodes; unsupported semantics may still be lossy when converted to formats that cannot represent them.


### Stage 3.13–3.15: native text export and GFM input

The native engine exports to TXT and Markdown. Markdown output supports headings, inline formatting, links, lists, blockquotes, fenced code and pipe tables; GFM task-list state is retained. The importer supports CommonMark plus GFM tables, strikethrough, task lists, autolink literals and tag filtering. TXT decoding is BOM-aware for UTF-8, UTF-16 and UTF-32; callers can override encoding and choose paragraph or line interpretation. Markdown table alignment is retained on export. The Markdown exporter is still being hardened for complete source-to-source fidelity; do not treat it as a lossless serializer. Relative local images and downloadable links are embedded when they resolve inside the Markdown source directory; EPUB resource links and FB2 embedded images are supported through tested conversion paths. External URLs are not fetched.

## Browser edition resource audit
The GitHub Pages web edition is a static application: conversion, EPUB audit, repair and verification execute locally in the browser. Its current browser routes support EPUB/KEPUB, FB2, DRM-free MOBI6 and compatible AZW, AZW3/AZW8 (KF8 skeleton/fragment import), TXT, Markdown, HTML/XHTML, DOCX, ODT, RTF and selectable-text PDF inputs. Outputs include EPUB 2/3, KEPUB, FB2/FB2.zip, FB3/FB3.zip, MOBI6, compatible AZW, basic standalone AZW3/AZW8, TXT, Markdown, HTML, DOCX, ODT, RTF and image-page PDF. These browser routes have format-specific fidelity limits; see [docs/WEB_CONVERSION.md](docs/WEB_CONVERSION.md) for the supported matrix and limitations. DRM-protected books, browser KFX routes and OCR for scanned PDFs are unsupported.


### Browser-side EPUB resource repair (Stage 3.27)

The GitHub Pages edition audits EPUBs locally. For selected EPUBs it can apply **unique filename-match repairs** and download repaired copies. The source file is never overwritten; ambiguous matches are never auto-selected.

The browser repair rebuilds the package as an uncompressed ZIP and places the required `mimetype` member first. The ZIP reader supports stored and DEFLATE members, verifies member sizes and CRC-32, and rejects encrypted, ZIP64, unsafe-path, overlapping and excessive-expansion archives. EPUB-to-EPUB round trips preserve manifest resources such as images and stylesheets where the package structure maps cleanly. Browser conversion preserves the core supported semantics and resources, but does not claim complete metadata fidelity or feature parity with the native desktop engine.

### Browser EPUB repair safety

The local ZIP reader rejects encrypted and ZIP64 archives, duplicate normalized member names, path traversal outside the archive root, unsupported compression methods, truncated entries, CRC/size mismatches, overlapping records and excessive archive expansion. Browser regression and Chromium integration tests exercise the local conversion and repair paths.

## Web privacy and upload handling

The web application and API share the same origin. Selected books are uploaded only to this EInkXT server, processed in temporary storage, and removed after the response. Set a conservative upload limit and expose the service only over HTTPS when used beyond localhost.
 Stage 4.175 adds a strict 1000:1 per-member ZIP expansion-ratio ceiling to native EPUB import, aligned with the FB2/FB3 archive safety policy.
