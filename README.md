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

**Project status: active development, version 0.4.201 (Stages 4.98–4.243).** The Python package, web build metadata and Flutter app are synchronized to version 0.4.201; the Flutter Android build number is 4243. Stage 4.243 upgrades the Android build toolchain to Gradle 9.9.3 and Android Gradle Plugin 9.5.0. Kotlin Gradle plugin remains at 2.4.10 to stay within the officially compatible AGP/Flutter toolchain. The Android emulator smoke test now lets the emulator action manage boot readiness and runs install, launch and process checks as single-line commands. Stage 4.242 accepts heading-only DOCX and ODT documents. Stage 4.241 runs Android installation and launch verification on a hardware-accelerated macOS runner. Stage 4.240 adds native Flutter DOCX and ODT export with valid OPC/ODF ZIP packages, heading hierarchy, paragraphs, line breaks, tabs, metadata and image alternative text; DOCX and ODT are now selectable mobile output formats. Stage 4.239 pins the known debug and release SHA-256 certificate fingerprints in CI, rejecting unexpected signing identities even when a keystore secret is populated. Stage 4.238 makes production signing mandatory for tagged Android releases and verifies the release certificate on ARM64, ARMv7 and universal APKs before publication. Stage 4.237 builds a separate debug APK and verifies its dedicated PKCS#12 debug certificate; release APKs retain independent production signing and certificate verification. Stage 4.236 verifies the SHA-256 signing-certificate fingerprint of the ARM64, ARMv7 and universal APKs against the configured PKCS#12 production keystore, preventing a successful build from silently shipping an APK signed with the fallback debug key. Stage 4.235 synchronizes all six built-in reader profiles and their image defaults across Desktop, browser and Android, corrects the Android launcher icon, and adds a signed universal APK with emulator installation verification. Stage 4.234 fixes the desktop window geometry: it starts maximized, keeps the queue/settings splitter and footer in stable positions whether advanced settings are expanded or collapsed, and reserves a scrollable advanced-settings viewport so the status and Convert button do not jump. All previously bilingual duplicate settings labels and options now switch to a single Russian or English label. Stage 4.233 extends Markdown semantic round-trip coverage to mixed nested blockquotes and lists, including blockquotes and nested ordered/unordered lists inside list items. Stage 4.232 adds a draggable vertical splitter between the book queue and conversion controls, keeps the full advanced settings form inside a vertical scroll area, and localizes the language label and automatic option without duplicated bilingual text. Stage 4.231 adds working device-aware image preparation to the native Flutter app: per-reader maximum image dimensions, JPEG quality control, optional grayscale and 16-level Atkinson dithering for static PNG/JPEG assets, while animated GIF/WebP/APNG resources remain untouched. Stage 4.230 fixes the browser Universal profile so selecting it restores the complete generic defaults instead of retaining the previous reader profile values, and corrects release workflow shell escaping that previously blocked GitHub Release publication. Stage 4.229 restores the complete desktop Generic/Universal image profile (optimization off, 1200 px, JPEG quality 84, color output) when switching from a device-specific profile; X4/X3 restore their own complete optimization defaults and Custom retains manual values. Stage 4.228 standardizes versioned desktop installer filenames and adds Windows x64 setup/portable assets, macOS Apple Silicon/Intel DMG and PKG installers, Linux x64/ARM64 DEB/RPM/self-installing RUN packages, and separate ARM64/32-bit ARM Android APKs to tagged GitHub releases. Stage 4.227 imports description, publisher, subjects, identifier, date and rights metadata from HTML, DOCX and ODT into the mobile book model, complementing the EPUB/FB2 metadata round-trip added in Stage 4.226. Stage 4.225 preserves manifest-declared PNG/JPEG/GIF/WebP assets and their inline positions when converting EPUB to FB2, embeds the images as FB2 binaries, imports those binaries back into the mobile book model, and re-embeds them in EPUB output. Plain-text exports use image alternative text; external, unsafe and unsupported image references are not fetched. Stage 4.224 validates each ZIP local header against its central-directory entry, checks local filenames, compression metadata, CRC/size declarations and data-descriptor values, bounds payload offsets before decompression, and rejects overlapping entry ranges. Stage 4.223 preflights ZIP central-directory declarations before decompression in the Flutter EPUB and Office importers, enforcing entry, per-file and aggregate expansion limits before archive inflation. Stage 4.222 accepts valid external EPUB navigation destinations without treating them as local package paths and resolves fragment-only TOC links against the current navigation document; regression fixtures cover HTTPS, mailto and fragment-only entries. Stage 4.221 adds end-to-end regression coverage for nested EPUB 3 navigation hierarchy round trips in the native Flutter adapter. Stage 4.217 preserves all built-in DOCX Heading 1–9 boundaries and section content order across Markdown, FB2 and EPUB exports. Stage 4.216 recursively preserves nested FB2 sections and the exact reading order of parent and child content across Markdown, FB2 and EPUB exports. Stage 4.215 maps HTML heading boundaries to book sections, Markdown headings and EPUB spine chapters with navigation entries. Stage 4.214 adds offline HTML/XHTML import with metadata, structural text extraction and active-content filtering; the latest public release is [`v0.4.191`](https://github.com/evoll/EInkXTBookConverter/releases/tag/v0.4.191).