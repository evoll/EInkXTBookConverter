# PDF OCR across platforms

This page records the shipped PDF OCR behavior by target. The static browser, offline Android and native Desktop/API routes do not have the same capabilities.

| Target | OCR location and languages | Page handling | PDF output |
| --- | --- | --- | --- |
| GitHub Pages browser | On-device browser processing; bundled Russian and English models | Auto mode OCRs pages with no or very little selectable text; all-page mode OCRs every page | Can preserve source PDF pages and add invisible selectable OCR text when the option is enabled; ordinary book-to-PDF output remains image-based |
| Android offline | On-device Android processing; Russian and English models bundled in the APK | Both auto and all modes OCR every page; off mode requires a configured native API | Routes page-separated recognized text through the selected ebook/document exporter; does not preserve scan artwork or overlay OCR on the source PDF |
| Desktop and self-hosted native API | Native Tesseract; supported installed language models | Off, auto and all modes | Selectable reflowed PDF export; optional searchable PDF output that retains the original PDF page artwork |

## Safety limits

| Target and route | Input size | Source pages | OCR pages | OCR render pixels per page | Recognized text |
| --- | ---: | ---: | ---: | ---: | ---: |
| GitHub Pages browser | 256 MiB | 20,000 | 1,000 | 20 million | 16 Mi characters |
| Android offline | 128 MiB app-side read limit | 1,000 | 1,000 | 10 million | 16 Mi characters |
| Desktop and self-hosted native PDF import | 256 MiB | 20,000 | 1,000 | 40 million | 16 Mi characters |
| Desktop and self-hosted searchable PDF output | 256 MiB | 1,000 | 1,000 | 10 million | 16 Mi characters |

The limits describe current application checks, not guarantees that every PDF within them will fit available device memory. In native import, the source-page ceiling is separate from the OCR-page ceiling because selectable-text pages may not need OCR. Searchable PDF output applies its 1,000-page limit to the whole source document. Android's OCR bridge independently rejects payloads over 256 MiB, while Flutter applies its 128 MiB per-file read limit before invoking the bridge.
## Privacy and network behavior

- GitHub Pages processes source PDF bytes in the browser. The static deployment bundles PDF.js and the Tesseract runtime/models. If the bundled PDF.js module cannot load, its code has a pinned CDN fallback; only the PDF.js code asset is requested, never the source PDF. Normal deployment uses the bundled same-origin module.
- Offline Android copies the PDF into app-private cache for rendering, OCRs on-device and deletes the temporary input after processing. It does not send the file to a server.
- The native API processes uploads on the configured server. Use the Native backend for the native Tesseract route; a self-hosted server must have the selected Tesseract language data installed.

## Output boundaries

Browser searchable-PDF mode preserves each source page and places invisible OCR word text using the browser viewport transform. It does not reconstruct table structure or guarantee perfect reading order; normal browser book-to-PDF conversion still renders image pages. The Android offline route uses page headings to retain source-page boundaries in text-based exports.

Native searchable PDF output preserves the original visible page and adds selectable OCR text. This native PDF-to-PDF option is independent of ordinary reflowed PDF export. It is not available in the GitHub Pages browser exporter or Android offline converter yet.
