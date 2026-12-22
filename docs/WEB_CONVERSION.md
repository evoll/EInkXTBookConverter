## EPUB metadata editing

Use **Edit metadata** next to a queued book and select EPUB 2, EPUB 3 or KEPUB. The GitHub Pages edition applies edits in the browser. Self-hosted conversion uses the native engine on its supported routes.

Send the source as multipart `file` to `POST /api/book-metadata` to inspect its fields. Set `metadata_overrides` in the `options` JSON sent to `POST /api/convert`. The available fields are `title`, `authors`, `series`, `series_index`, `language`, `subjects`, `description`, `publisher`, `date` and `identifiers`. Use arrays of strings for authors, subjects and identifiers and strings for the other fields. Omit a field to retain its source value. Send an empty array or string to clear it. Clearing a required EPUB field uses a valid placeholder for title or language, or generates a new identifier.

## Book image previews

The per-file **Preview images** action in GitHub Pages uses the browser's image transform. Self-hosted Web uses the same-origin native preview on routes served by the native API.

Send `file` as a multipart upload to `POST /api/book-images`. An inventory response contains image indices, package paths, media types, encoded sizes and cover flags. To request one PNG or JPEG as binary data, include its zero-based `index`. Set `processed=true` and provide the same `options` JSON used by `/api/convert` to apply the export transform. The binary response includes `X-Image-Width` and `X-Image-Height` headers.

## Stage 4.275 — FB3 OPC package compatibility

The GitHub Pages browser converter now follows FB3 OPC relationships instead of relying only on fixed `fb3/body.xml` and `fb3/description.xml` locations. It resolves the root Book relationship, the description-to-body relationship and image relationships relative to the source part, supports bounded nested `.fb3` packages inside `.fb3.zip`, and validates relationship IDs/targets. Import/export retains annotation, publisher, date, classification subjects, document identifier, rights, authors and cover/image resources. Browser ZIP safety limits remain in force; unsupported ZIP64, encrypted entries and unsafe paths are rejected.

# GitHub Pages browser conversion

The GitHub Pages edition is a static application. It downloads HTML, JavaScript and the WebAssembly format-policy module; book processing runs locally in the user's browser. Folder selection is supported in browsers exposing the `webkitdirectory` file-picker attribute; selected files are queued individually and downloaded individually.

## Local conversion

No conversion API, external server address, CORS configuration or upload service is required. Source files are read with the browser File API and remain on the device. Output files are generated as browser Blobs and downloaded directly.

Current GitHub Pages browser-local routes:

- Inputs: EPUB, KEPUB, FB2, FB3 and FB3 ZIP wrappers, DRM-free MOBI6 and compatible AZW plus AZW3/AZW8 (KF8 skeleton/fragment import), TXT, Markdown, HTML/XHTML, DOCX, ODT, RTF, and PDF (selectable text plus browser-local OCR for scanned pages; OCR supports Russian and English). KFX is server-only and is not parsed in the static browser runtime.
- Outputs: EPUB 2, EPUB 3, KEPUB, FB2, FB3 and FB3 ZIP wrappers, native unencrypted MOBI6 and compatible AZW, native AZW3/KF8 and AZW8/KF8, TXT, Markdown, HTML, DOCX, ODT, RTF, and PDF. For PDF input and PDF output, the optional searchable-PDF setting preserves source pages and adds an invisible OCR layer; book-to-PDF output keeps rendered page artwork and adds an invisible selectable text layer from the same layout pass.
- EPUB tools: package/resource audit, unique filename-match repair, ZIP CRC verification.

The local EPUB reader validates central-directory entries and CRCs, handles stored and DEFLATE ZIP members, and rejects encrypted and ZIP64 archives. Repair changes only references with one unambiguous filename candidate. The original source is not overwritten. The repaired EPUB is rebuilt with the required uncompressed `mimetype` entry first.

The browser engine preserves core text, chapter structure, recognized embedded images, EPUB/FB2/FB3 cover metadata and basic formatting for the supported local formats. Browser FB3 import/export follows OPC root, description and body relationships, resolves relative image targets, retains supported bibliographic metadata and handles bounded nested FB3 ZIP wrappers. It is still a bounded browser adapter rather than a claim of complete parity with every native FB3 extension or arbitrary OPC relationship type. GitHub Pages also provides device-profile image resizing and grayscale conversion for static PNG/JPEG assets, with optional 16-level Atkinson error-diffusion dithering when grayscale is enabled, safe cleanup of empty attribute-free inline wrappers, preservation controls for styles, internal links, footnotes, covers and metadata, chapter-split preview/application, and browser-local ZIP compression modes (fast/store, standard/adaptive, maximum/aggressive). These operations use browser APIs only and do not upload source files. Browser cleanup intentionally matches the native cleaner's conservative safe-wrapper removal rather than claiming the full Python resource graph/audit engine. PDF import extracts selectable text and performs browser-local OCR for scanned pages; OCR is bounded by the browser safety limits and does not recreate page layout. PDF export keeps the rendered page artwork and adds an invisible selectable text layer generated from the same layout pass. It remains fixed-layout and does not restore semantic document structure. KF8/AZW3/AZW8 import reconstructs XHTML skeletons/fragments and embedded images. Native AZW3 output generates PalmDB/KF8 skeleton, fragment and heading-derived TOC records. HUFF/CDIC is supported for import; DRM, KFX and referenced non-image resources remain unsupported. Browser MOBI6 supports unencrypted uncompressed/PalmDOC/HUFF-CDIC text, common EXTH metadata and recognized image records; DRM remains unsupported.

## Self-hosted conversion API

The optional FastAPI service is the full native web conversion mode, separate from the static GitHub Pages edition. It processes uploads server-side in bounded temporary storage and exposes the native output catalog through `GET /api/formats`. KFX is disabled in the web edition by default. To re-enable it for a self-hosted deployment, set `EINKXT_ENABLE_KFX=1` and set `"features": {"kfx": true}` in the deployed `web/version.json`; both switches must be enabled. The API then advertises DRM-free monolithic KFX `.kfx` input and KFX export through the same `ebook-rs` adapter used by Desktop. KFX is restricted to the native backend and is never routed through Calibre. GitHub Pages remains KFX-free and cannot run the native engine. This is native KFX support, not a Calibre dependency. KFX-ZIP, DRM-protected, Kindle in Motion and specialized notebook variants remain unsupported. The API exposes the other native Desktop conversion outputs, including FB3, MOBI/AZW, AZW3/AZW8, PDF, DOCX, ODT and RTF. When `ebook-convert` is installed on the self-hosted server, `GET /api/formats` also advertises the optional `calibre` and `auto` backends; the web UI then exposes the same Native / Calibre / Auto engine choice as Desktop. Native remains the default. Calibre is server-only, is never downloaded to or run by the browser, and may reject formats unsupported by the installed Calibre build. GitHub Pages hides the engine selector and continues to use its browser-local routes; it cannot host Calibre or any other server executable. KFX always requires the native backend and explicit KFX opt-in. The web queue supports multi-file selection, removable file rows, clear-all and folder import where the browser supports directory picking. Its UI also exposes the balanced/X4/X3/archive/compact presets, cleanup and EPUB compression in both browser-local and self-hosted modes, plus a pre-conversion chapter-split preview. The static browser engine uses conservative DOM cleanup and browser CompressionStream; the native API uses the full Python cleanup and server-side compression implementation. DOCX export is a semantic WordprocessingML subset and does not claim complete Word feature fidelity. The service removes temporary work files after the response.

## WebAssembly build

`web/wasm/format_core.wat` is compiled by WABT during the Pages build. CI updates the static base64 payload and validates the exported input/output route policy. The conversion and EPUB package logic is currently implemented in the browser JavaScript module `web/local-converter.js`; the WASM module validates which browser routes are exposed.

## Build and test

```bash
sudo apt-get install wabt
python tools/build_wasm_core.py
node tests_web/test_wasm_core.mjs web/wasm/format_core.wasm
node --check web/app.js
```

The browser integration test serves the `web/` directory as static files, uses Chromium to convert TXT to FB2, audits and repairs a test EPUB, verifies ZIP CRCs, and asserts that no `/api/` requests occur.

```bash
python -m pip install -e ".[test,browser-test]"
python -m playwright install --with-deps chromium
python -m pytest -q tests_web/test_epub_repair_browser.py
```

The Pages workflow compiles the WAT source, validates the local route table, vendors PDF.js into the static artifact, assembles the site and deploys it to GitHub Pages. Browser integration also asserts that conversion and EPUB tools do not issue requests to external hosts; only same-origin static assets are fetched.

## PDF OCR

The GitHub Pages build bundles a pinned PDF.js browser runtime, Tesseract.js and Russian/English trained data. Its PDF.js loader has a pinned CDN fallback only if the bundled module cannot be loaded; source PDF bytes are never sent to that CDN or to a conversion server. The self-hosted API needs the optional `pdf-ocr` extra and a system Tesseract executable with the selected language models installed; select the Native backend for OCR. Browser auto mode OCRs pages with no or very little selectable text, while all-page mode replaces each page’s extracted text with OCR output. Browser OCR supports only the bundled `rus` and `eng` models and is bounded to 256 MiB input, 20,000 pages, 1,000 OCR pages, 20 megapixels per rendered OCR page and 16 Mi characters across selectable and OCR text.

Browser-local PDF OCR exposes selectable or recognized text to EPUB, FB2, TXT, Markdown and other supported exports, but does not recreate source page layout. Ordinary browser-local book-to-PDF output remains image-based. For PDF input, the opt-in searchable-PDF mode keeps original pages and adds an invisible OCR layer. Android also performs PDF OCR offline using bundled Russian and English models: `off` keeps selectable page text without OCR; `auto` OCRs pages with fewer than 24 non-whitespace selectable characters; and `all` OCRs every page. Android searchable-PDF output requires `auto` or `all`. Other Android outputs reflow selectable or recognized page text and do not preserve scan artwork. Android's limits are 128 MiB input, 1,000 source pages, 1,000 OCR pages, 10 megapixels per rendered page and 16 Mi characters. The native Desktop/API path supports both selectable reflowed PDF and optional searchable PDF output that preserves the original page artwork. See [PDF OCR across platforms](PDF_OCR.md) for the exact mode and limit matrix.
