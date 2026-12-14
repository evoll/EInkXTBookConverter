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

**Project status: active development, version 0.4.289 (Stages 4.98–4.390).** Python/Desktop, browser/GitHub Pages, self-hosted API and Flutter/Android release metadata are synchronized to 0.4.289. Android build number 4390 is derived from Stage 4.390. Stage 4.390 preserves folder structure in batch output across Android, browser folder selection and Desktop. Stage 4.388 removes Flutter analyzer diagnostics that blocked the Android validation workflow. Stage 4.387 reserves collision-safe names for duplicate outputs across Android folder and file-picker saves. Stage 4.386 shows the actual saved filename in Android conversion status when the provider reports it. Stage 4.385 added provider-reported names for batch-folder output. Stage 4.384 prevents same-run Android outputs with matching names from overwriting one another when overwrite-existing is enabled. Stage 4.383 shows Android folder-import source paths in the queue and conversion status while retaining safe flattened output names. Stage 4.382 keeps original SAF paths in deduplication identities so distinct nested books with flattened display names remain distinct. Stage 4.381 calculates path-backed file-selection identities in bounded chunks so Android deduplicates individual-file and folder imports without buffering the book. Stage 4.380 makes Android folder imports deduplicate same-name books by content while streaming into cache. Stage 4.379 makes Android cover asset identifiers collision-safe. Stage 4.378 fixes cover-only EPUB metadata resources in browser-local exports. Stage 4.377 adds independent cover and interior image optimization switches across Desktop, browser-local Web, the native API and offline Android. Stage 4.376 adds per-book image-optimization exclusions to Desktop, browser-local Web, the native API and offline Android while retaining only source paths. Stage 4.375 disables the web cover actions when the selected output cannot carry a cover. Stage 4.374 adds per-book cover selection, removal and reset to the offline Android image preview for EPUB, FB2 and FB3 output. Stage 4.373 adds the same output-only controls in Desktop, browser-local Web and the native conversion API; overrides reference imported image resources and leave the source file unchanged. Stage 4.372 aligns the mobile browser layout assertion with the stacked conversion card. Stage 4.371 aligns the browser integration setup with collapsible grouped settings. Stage 4.370 adds the initial empty-queue hint and completes key Russian and English interface labels. Stage 4.369 reorganizes the web workflow into book queue, output and grouped settings panels while retaining the existing visual style. Stage 4.368 applies per-book metadata edits to MOBI, AZW, AZW3 and AZW8 through native and browser-local exporters; Android uses the native server for these formats. Series edits are unavailable for MOBI/KF8. Stage 4.367 applies per-book metadata edits to FB3/FB3.zip across native, browser and Android offline converters. Stage 4.366 bounds Android lazy source reads to the per-file limit. Stage 4.365 applies per-book metadata edits to FB2 and FB2.zip output across native, browser and Android offline converters. Stage 4.364 extends per-book EPUB metadata editing to offline Android. Stage 4.363 adds per-book EPUB metadata editing in the browser, including GitHub Pages. Stage 4.362 adds per-book metadata editing for native EPUB export in Desktop and self-hosted Web. Stage 4.361 adds image processing presets that retain their tonal settings when the device profile changes. Stage 4.360 adds Android offline image previews and a native API image inventory and preview endpoint for self-hosted Web. Stage 4.359 adds per-book image previews to Desktop and browser-local Web. Stage 4.358 adds brightness, contrast, background whitening, gray palettes and dithering controls to Desktop, browser-local Web and Android offline, with the same options available through the native API. Stage 4.357 keeps Android book queues path-backed, loads each source only when needed, and adds a persisted 1–4 worker limit; Stage 4.356 adds bounded path-based Desktop conversion and hardens Android SAF output handoffs. Stage 4.354 reserves collision-safe temporary handoff files for concurrent Android batch saves. Stage 4.353 caches Android queue content identities to avoid repeatedly hashing existing books. Stage 4.352 fixes queue deduplication so same-name, same-size books with different content are retained. Stage 4.351 disables the conversion-status details button when no messages are available. Stage 4.350 labels the Android app-bar overflow menu for screen readers and disables its Clear list command while conversion is running. Stage 4.349 adds descriptive accessibility labels to Android queue actions. Stage 4.348 adds localized unit-aware semantic announcements to Android image-processing and chapter-size sliders. Stage 4.347 keeps the Android queue-count live region available after the queue becomes empty. Stage 4.346 adds live announcements for Android queue-count changes. Stage 4.345 adds named semantics to queued Android books and live-region announcements for conversion status. Stage 4.344 adds explicit screen-reader semantics and selected-state announcements to Android Converter/Settings tabs. Stage 4.343 stacks the Android file/folder upload actions on compact phone widths and adds Converter/Settings widget coverage at 360×800 and 320×720. Stage 4.342 refines the Android mockup upload target with a rounded dashed outline and adds widget regression coverage for the primary Converter/Settings layout. Stage 4.341 rebuilds the Android screens around the supplied two-tab Converter/Settings mockup, adds optional API-key transport, persistent output-folder handling, overwrite and open-after-conversion behavior. Stage 4.340 stabilizes the Desktop queue/settings splitter at the reference proportions. Stage 4.339 replaces the green Android launcher artwork with the Desktop document-and-arrow identity. Stage 4.338 rejects truncated Android SAF folder-cache reads when a temporary file changes between its size check and streamed ingestion, preventing corrupted partial books from entering the conversion queue. Stage 4.337 confines cache cleanup to regular native handoff files inside the canonical app cache, preventing malformed method-channel paths from deleting unrelated app data. Stage 4.336 ensures malformed native folder-import metadata cannot strand a valid SAF cache handoff file; invalid entries are counted as read failures and cache cleanup still runs. The Linux x64 Desktop bundle is pinned to Ubuntu 24.04 because the rolling Ubuntu 26.04 image no longer provides the existing Qt runtime package set. The Android API 35 emulator smoke test now disables the package verifier and retries transient integrity-verification timeouts without relaxing its bounded install/launch checks. Stage 4.335 removes orphaned SAF folder-import and batch-output cache handoff files once per Android process start, while preserving unrelated cache entries and preventing Activity/FlutterEngine reconfiguration from deleting live handoffs. Stage 4.334 bounds Android folder-import cache ingestion by the queue's remaining byte and book-count budgets, preflights file sizes and duplicates, streams cache files with a hard read ceiling and cleans every temporary file. Stage 4.333 guarantees that Android SAF provider output streams are closed even when opening a validated temporary source fails, while preserving the bounded streaming copy and partial-document cleanup behavior. Stage 4.330 adds automated desktop splitter sizing and drag-resize regression coverage at four common window geometries while retaining the Stage 4.312 2:1 pane proportions and 190 px settings minimum. Stage 4.331 preserves simple and compound ebook extensions when Android bounds exceptionally long SAF output filenames, keeping the derived document MIME type correct. Stage 4.329 hardens the Android SAF save boundary for every conversion path: native Android sanitizes output names and derives document MIME types from validated file extensions instead of trusting caller-supplied metadata. Stage 4.328 validates native API response filenames and MIME metadata before Android saves converted output, rejecting path traversal, control characters, mismatched extensions and MIME spoofing. Stage 4.327 bounds Android native API response bodies (8 MiB for JSON and 256 MiB by default for binary conversion/repair), rejecting oversized Content-Length values before buffering and enforcing the same ceiling incrementally for chunked streams. Stage 4.326 makes Android SAF input enumeration and output-name collision checks fail closed when a document provider returns a null cursor, preventing provider query failures from being misreported as empty folders or free filenames. Stage 4.324 applies the server-advertised upload-size ceiling centrally to every Android native API operation (conversion, structure preview, EPUB audit, repair and verification), rejecting oversized payloads before any request body is sent. Stage 4.323 accepts the native server's full 2048 MiB upload limit and rejects Unicode control, invisible formatting and bidirectional spoofing characters in server-provided format labels. Stage 4.322 hardens Android native API capability discovery by validating output-format IDs, sanitizing labels, filtering unsafe input extensions, rejecting malformed upload-size limits and enforcing the explicit server KFX feature gate. Stage 4.319 rejects non-finite numeric values when restoring Android preferences, clamps before rounding, and adds executable Dart unit tests for persisted boolean, choice and numeric values. Stage 4.318 aligns the transitive MOBI/KF8 module imports with the browser cache key and extends the version audit across the full browser module chain. Stage 4.317 synchronizes every browser asset cache-busting key and static HTML stage label with the manifest, and extends the version audit to prevent future drift. Stage 4.316 extends regression coverage across all persisted Android preferences, including strict enum/boolean validation, bounded numeric settings, profile catalog membership and output-format reconciliation; no conversion behavior or defaults change. Stages 4.282–4.298 extend Android offline EPUB auditing and repair, FB2 ZIP/FBZ and EPUB 2 export, TXT/Markdown option parity, batch output folders, Russian/English localization, chapter splitting and HTML export; browser batch output-folder support and layout refinements are included. Stage 4.299 aligns browser runtime asset cache keys. Stage 4.301 synchronizes the visible browser version tooltip with the package and release manifest; Stage 4.302 corrects the Android offline capability documentation to match the implemented Flutter format matrix and its explicit limitations. Stage 4.303 synchronizes Web and Android release-stage metadata and adds manual release-workflow dispatch. Stage 4.304 makes manual Android validation builds independent of production signing secrets while retaining mandatory production signing for tagged releases. Stage 4.305 persists the Android batch-output Storage Access Framework folder grant across app restarts, retains the previous destination when the picker is cancelled, and requires a write permission grant. Stage 4.306 commits the selected output-folder preference before changing the active URI or releasing the previous grant, with rollback if persistence fails. Stage 4.307 restores an Android batch-output URI only while its persisted read/write grants remain valid and clears stale preferences after grant revocation. Stage 4.308 revalidates the grant before each output write and clears the destination immediately if access is revoked while the app remains open; the Android emulator smoke test uses non-streaming APK installation with verifier prompts disabled. Stage 4.309 stops retrying a failed SAF batch destination for subsequent books and continues through the per-file save dialog fallback. Stage 4.310 makes the Android emulator smoke launch use the declared activity directly with bounded retries to tolerate transient system-service ANRs. Stage 4.320 validates restored Android output-format IDs against the local format catalog before the converter UI builds, then restores server-only formats only after connected server capabilities confirm them. Stage 4.319 hardens Android persisted-preference restoration against NaN/Infinity and stale values. Stage 4.318 completes transitive browser cache-key synchronization. Stage 4.317 aligns the browser entrypoint cache keys and static stage metadata. Stage 4.316 audits restored Android preference contracts with expanded regression coverage. Stage 4.315 preserves the active batch-output read/write permission pair when the same SAF tree is also selected for input; the importer neither re-takes nor releases that existing grant. Other input-tree grants are released after cache copy. Physical-device provider validation remains open. Stage 4.314 releases the temporary SAF read grant for a selected input folder after recursively copying supported files into app cache, including on failure, while preserving the separately persisted batch output-folder grant. Physical-device provider validation remains open. Stage 4.313 adds a two-tab Android bottom navigation with Converter as the default screen, moves server and language controls to Settings, adds persistent System/Light/Dark appearance modes, and clarifies SAF subfolder selection while validating persisted read grants. KFX remains disabled on GitHub Pages; the explicit self-hosted opt-in is retained. Stage 4.281 adds offline Android structure analysis in a worker isolate with estimated chapter sizes, word/paragraph counts, missing-heading and long-section diagnostics, and local preview without uploading source files; when a native API supports the selected format, Android continues to use the Desktop planner. This local analyzer is an approximation based on the Flutter book model. Stage 4.279 aligns GitHub Pages structure auditing and chapter splitting with Desktop: the browser reports top-level heading and structure counts, missing-heading and long-section warnings, native-style split proposals and per-chapter size estimates; enabling chapter splitting follows existing heading boundaries rather than a browser-only byte threshold. KFX remains disabled in the static Pages build and can be re-enabled only through the explicit self-hosted server + manifest opt-in. Stage 4.278 adds bounded offline Android FB3 and FB3 ZIP import/export through OPC relationships, retaining core metadata, section hierarchy and supported validated raster images while rejecting unsafe package paths and relationships. Broader third-party corpus and physical-device validation remain outstanding. Stage 4.277 adds offline Android KEPUB input/output using the EPUB 3 package pipeline: `.kepub` and `.kepub.epub` sources are accepted and exports use `.kepub.epub`. The adapter preserves readable EPUB content and package resources but does not synthesize Kobo-specific reading-statistics spans. Stage 4.276 adds bounded offline Android RTF text import/export with Unicode, ANSI codepage and escaped-control handling; Android now includes RTF in its local format catalog while retaining the optional native API for the remaining Desktop formats. Stage 4.275 brings the GitHub Pages FB3 importer/exporter closer to the native OPC implementation: it resolves root, description and body relationships, relative image targets and nested FB3.zip packages, and preserves annotation, publisher, date, subjects, identifier and author metadata. Stage 4.274 adds native EPUB navigation integrity auditing to the self-hosted API and Android report, including duplicate IDs, broken fragment links, footnote/noteref relationships, backlinks and explicit issue details. Desktop and GitHub Pages already expose the corresponding navigation audit; Android now receives and summarizes the same findings when connected to the native API. Stage 4.273 adds optional Atkinson dithering with 16 grayscale levels to native Desktop and browser conversion, routes the same setting through the Android native API, and preserves transparent PNG alpha. The option is available when grayscale image processing is enabled and remains off by default. Stage 4.272 adds optional Calibre / Auto conversion backends to the self-hosted web API and Android server-assisted mode when Calibre is installed, while GitHub Pages remains browser-local and KFX remains native-only. Stage 4.271 extends offline Android image optimization to embedded DOCX/ODT assets and aligns advanced-setting ranges with Desktop. Stage 4.270 presents native chapter split analysis as a readable Android report. Stage 4.269 adds native API chapter split preview to Android. Stage 4.268 added explicit approval for ambiguous EPUB resource repairs and persistent Android conversion settings. Stage 4.267 hardens Android server URL validation, enables multi-file picking and cleans failed folder imports. Stage 4.266 adds optional Android server-assisted parity with the native Desktop/Web API, dynamic format discovery, shared conversion settings and EPUB audit/repair/verification while retaining offline Flutter conversion. Stage 4.265 disables KFX in the web edition by default, keeps an explicit server + manifest opt-in for future reactivation, and adds folder batch import and clear-queue controls to the browser UI. Stage 4.264 preserves composite multilevel DOCX numbering in Flutter imports, including ancestor-level numbering formats such as 1.a) and 1.b). Stage 4.263 introduced the native self-hosted KFX route; Stage 4.265 now disables it by default and retains an explicit opt-in for self-hosted deployments. Desktop-aligned presets, cleanup, EPUB compression and chapter-split preview remain available in the web application. Stage 4.262 imports preformatted code paragraphs from DOCX and ODT by recognized paragraph styles, preserving leading spaces, tabs and line breaks through Markdown and Office round trips. Stage 4.261 preserves validated code-language identifiers across HTML/XHTML, EPUB and Markdown code-block import/export. Stage 4.260 preserves EPUB XHTML preformatted code blocks without trimming indentation, tabs or line breaks when converting to Markdown, TXT, FB2, DOCX and ODT. Stage 4.259 preserves preformatted HTML/XHTML and Markdown code blocks through EPUB and Markdown export, with readable code formatting in FB2, DOCX and ODT. Stage 4.258 preserves HTML/XHTML horizontal rules and Markdown thematic breaks through semantic EPUB export, with readable fallbacks for TXT, FB2 and Office formats. Stage 4.257 imports native DOCX numbering and ODT list structures into the Flutter book model, retaining ordered marker styles, starting values, nested levels and bullets for round-trip conversion. Stage 4.256 exports Flutter book lists as native semantic Word and OpenDocument list objects. Stage 4.255 fixes HTML/XHTML import so adjacent text and inline formatting inside generic containers remain in one paragraph, with semantic block boundaries preserved. Stage 4.254 preserves explicit ordered-list type metadata through Flutter HTML-to-EPUB conversion, resolving ambiguous singleton alphabetic/Roman markers (i/I) without heuristics. Stage 4.253 reconstructs semantic nested ordered/unordered lists when exporting imported HTML/XHTML and EPUB content, preserving alphabetic/Roman list styles, start values and item overrides in EPUB XHTML. Stage 4.252 preserves decimal, alphabetic and Roman ordered-list `type` markers in HTML/XHTML and EPUB, including alphabetic sequences beyond `z`. Stage 4.251 preserves ordered-list `start`, per-item `value` and `reversed` numbering semantics, including nested lists. Stage 4.250 preserves ordered and unordered HTML/XHTML and EPUB list markers and nested list depth in Markdown-compatible output and readable text exports. Stage 4.249 imports safe HTTP/HTTPS/mailto body hyperlinks from EPUB and FB2 into the mobile book model, then preserves them through EPUB/FB2 and Markdown exports; TXT/DOCX/ODT retain destinations as visible text. Active schemes, credential-bearing URLs, control characters, unresolved fragments and unsupported relative destinations are rejected. Stage 4.248 preserves safe HTML/XHTML links through EPUB, FB2 and Markdown exports, retains destinations as visible text in TXT/DOCX/ODT, and rejects active schemes, credential-bearing URLs, control characters, unresolved fragment-only links and unsupported relative targets. Stage 4.247 preserves validated inline PNG/JPEG/GIF/WebP `data:` images from HTML/XHTML through EPUB and FB2 export, deduplicates repeated data URI references when alternative text is identical while preserving per-image alternative text, enforces signature/dimension/pixel/aggregate-size limits, and never fetches relative or remote URLs. Stage 4.246 extends GitHub-style Markdown footnotes to mixed nested blockquote/list container paths, preserves continuation indentation and sibling boundaries, scopes code fences to their containers, and resolves nested footnote dependencies without recursion. Stage 4.245 pins the exact Flutter 3.50.1 / Dart 3.14 dependency graph with SHA-256 lockfile checksums and enforces it in Android CI and tagged releases.

Target formats: FB2, EPUB 2/3, KEPUB, AZW3, AZW8/KFX, PDF, TXT, Markdown, native DOCX, ODT and RTF. Native PDF support currently extracts selectable text and creates reflowed PDFs; it does not OCR scans or preserve fixed page layout. DRM-protected files are not supported.

## Architecture

- `book_model.py` — format-neutral metadata, semantic content nodes, resources and diagnostics.
- `importers/` and `exporters/` — native format adapters, including semantic DOCX, ODT and RTF writers.
- `engine/` — native transformations and conversion orchestration.
- `conversion/calibre.py` — optional Calibre backend only; it is not the primary engine.
- `conversion/dispatcher.py` — selects native conversion first and permits explicit Calibre fallback.
- `src/einkxt_book_converter/ui/` — cross-platform PySide6 desktop application.
- `web/` — static GitHub Pages browser converter. Inputs include EPUB/KEPUB, FB2, FB3 and FB3 ZIP wrappers, unencrypted MOBI6 and compatible AZW, standalone KF8/AZW3/AZW8, TXT, Markdown, HTML/XHTML, DOCX, ODT, RTF and selectable-text PDF. Outputs include EPUB 2/3, KEPUB, FB2, FB3 and FB3 ZIP wrappers, TXT, Markdown, MOBI6, compatible AZW, basic standalone KF8/AZW3/AZW8, HTML, DOCX, ODT, RTF and image-page PDF. EPUB audit, deterministic resource repair and CRC verification run locally; books are not uploaded and no conversion API is required. KFX is disabled in the web edition by default. A self-hosted deployment can restore it by setting `EINKXT_ENABLE_KFX=1` and `features.kfx=true` in `web/version.json`; GitHub Pages remains KFX-free. Browser PDF import does not perform OCR; browser PDF export is rasterized, not searchable or reflowable. The Pages build also applies safe empty-wrapper cleanup, device-profile PNG/JPEG optimization, preservation controls and browser-local ZIP compression without uploading books.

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

The native Flutter client in `mobile/flutter/` is the repository's only Android application. CI builds separate ARM64 and 32-bit ARM release APKs named `EInkXTBookConverter-<version>-android-arm64.apk` and `EInkXTBookConverter-<version>-android-arm.apk`; both are attached to tagged GitHub releases. The retired root-level WebView/Gradle wrapper and its duplicate build pipeline have been removed. Flutter CI runs analysis, unit tests and both architecture-specific release builds; the current converter supports offline TXT, Markdown, HTML/XHTML, FB2, FB3/FB3.zip, EPUB 3, KEPUB, RTF, DOCX and ODT, with documented mobile fidelity limits. The optional native API mode provides the Desktop/Web server format matrix, including PDF, MOBI/AZW/KF8 and other formats that are not implemented in the offline Flutter engine. See [Flutter Android build and migration status](docs/ANDROID.md) and [the Flutter client](mobile/flutter/README.md).

## Desktop release builds

CI creates standalone Windows, Linux and macOS desktop bundles and smoke-tests each executable. CI artifact labels include the synchronized package version and target architecture. A tagged release workflow checks that the tag matches the package version, rebuilds all platforms and publishes versioned installers and portable archives with a source archive and SHA-256 checksums.

## Standalone desktop bundles

The CI workflow builds and smoke-launches standalone desktop bundles for Windows, Linux and macOS. Tagged releases use these versioned names: Windows `EInkXTBookConverter-<version>-win-x64.exe` and `...-win-x64-portable.zip`; macOS `...-osx-<arch>.dmg` and `...-osx-<arch>.pkg`; Linux `...-linux-<arch>.deb`, `.rpm` and `.run`. Android releases include `...-android-arm64.apk` and `...-android-arm.apk`. CI artifacts are similarly versioned and architecture-specific. Bundles include the Qt runtime; Calibre remains an optional external backend.

A tagged release is published when a `vX.Y.Z` tag matches the package version in `pyproject.toml`. Each release includes platform bundles, a source ZIP and `SHA256SUMS.txt`. The latest published release is [v0.4.256](https://github.com/evoll/EInkXTBookConverter/releases/tag/v0.4.256), with Windows x64, macOS Intel/Apple Silicon, Linux x64/ARM64 and Android ARM/ARM64 packages.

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

Desktop, the browser and Android offer brightness, contrast, background whitening, grayscale palettes of 2, 4, 16 or 256 levels, and Atkinson and Floyd–Steinberg dithering. Enable image optimization in Advanced settings to apply these settings to exported images. Native conversions also accept these settings through the self-hosted API and CLI JSON options. Image processing presets include Original, Photo, 4 gray levels, 16 gray levels, Monochrome engraving, Document and Custom. Device profiles control the maximum image side and JPEG quality independently. Pillow ships as a native engine dependency. Select a queued book in Desktop, use the preview button in the web queue or use the Android file action menu to check image dimensions, encoded sizes and the result of the active image settings. Current device presets are `generic`, the unified `x4` profile for X4 Classic/X4 Pro, `xteink_x3` (792×528), and `custom`; the obsolete `x4_classic`, `x4_pro`, and `crosspoint` values are accepted only as compatibility aliases and migrated to `x4`. Resizing preserves aspect ratio, alpha images remain PNG, and SVG/GIF are passed through unchanged. The web and desktop interfaces support Russian and English; language can be selected manually or follow the operating-system/browser language by default. GitHub Pages conversion and EPUB audit/repair run locally in the browser and do not upload source books.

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

`report.issues` contains heading checks and long-section warnings; `report.split_proposals` proposes review points for oversized nodes. Proposals are informational: the engine does not split or rewrite chapters automatically. Desktop and browser editions expose structure analysis and chapter-split preview controls; applying a split follows the reviewed heading boundaries.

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
