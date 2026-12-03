# Stage 4.84 — Browser-local PDF support and same-origin PDF.js

## Changes

- Added selectable-text PDF import to the static browser converter using the pinned PDF.js 6.5.438 API.
- Added browser PDF export as image-backed pages. This output is intentionally documented as rasterized, non-searchable and non-reflowable.
- Scanned PDFs requiring OCR are rejected with an explicit message; OCR is not implemented.
- GitHub Pages build now vendors PDF.js, its worker, CMaps, standard fonts and decoder WASM into the static artifact. Runtime PDF parsing no longer depends on a third-party CDN or conversion endpoint.
- Browser integration CI prepares the same pinned PDF.js assets before running Playwright.
- Corrected PDF.js loading-task cleanup and the selectable-text guard after browser tests exposed the API and syntax errors.
- Reworked browser integration download assertions to capture generated Blobs directly, then validate DOCX→FB2, ODT output and EPUB ZIP structure instead of relying on flaky browser download-event timing.
- Updated the README and web conversion documentation to distinguish native desktop PDF behavior from browser PDF limitations.

## Validation

- Python suite: **386 passed, 1 skipped**.
- Browser integration: **1 passed**, including PDF selectable-text import and image-page PDF export.
- WASM format-policy build and route tests passed.
- GitHub Pages static build and deployment passed with locally bundled PDF.js.
- Windows x64 desktop bundle smoke test passed; installer and portable archive were produced as separate artifacts:
  - `EInkXTBookConverter-release-windows-x64`
  - `EInkXTBookConverter-portable-windows-x64`
- The portable build uses PyInstaller `--contents-directory data`, so runtime support files are placed in `data` rather than `_internal`.

## Browser PDF limitations

- PDF import extracts selectable text only.
- No OCR for scanned pages.
- Browser PDF export rasterizes content into image pages.
- Native desktop PDF import/export remains a separate native route.

## Follow-up

Continue porting the remaining native desktop format routes into the browser/WASM edition, especially MOBI, AZW3/AZW8 and KFX, and maintain full cross-platform packaging validation.
