# PDF OCR across platforms

This page records the shipped PDF OCR behavior by target. The static browser, offline Android and native Desktop/API routes do not have the same capabilities.

| Target | OCR location and languages | Page handling | PDF output |
| --- | --- | --- | --- |
| GitHub Pages browser | On-device browser processing; bundled Russian and English models | Auto mode OCRs pages with no or very little selectable text; all-page mode OCRs every page | Can preserve source PDF pages and add invisible selectable OCR text when enabled. Book-to-PDF output keeps rendered page artwork and adds an invisible selectable text layer from the same layout pass |
| Android offline | On-device Android processing; Russian and English models bundled in the APK | Off keeps selectable page text without OCR; auto OCRs pages with fewer than 24 non-whitespace selectable characters; all OCRs every page. Searchable PDF requires auto or all. | PDF-to-PDF can preserve source page artwork and add invisible OCR text; PDF-to-EPUB can retain each full-page image with its extracted or OCR text in the same section |
| Desktop and self-hosted native API | Native Tesseract; supported installed language models | Off, auto and all modes | Selectable reflowed PDF export with supported embedded raster illustrations; optional searchable PDF output that retains the original PDF page artwork |

## Safety limits

| Target and route | Input size | Source pages | OCR pages | OCR render pixels per page | Recognized text |
| --- | ---: | ---: | ---: | ---: | ---: |
| GitHub Pages browser | 256 MiB | 20,000 | 1,000 | 20 million | 16 Mi characters across selectable and OCR text |
| Android offline | 128 MiB | 1,000 | 1,000 | 10 million | 16 Mi characters; PDF-to-EPUB page images have a 64 MiB aggregate limit |
| Desktop and self-hosted native PDF import | 256 MiB | 20,000 | 1,000 | 40 million | 16 Mi characters |
| Desktop and self-hosted searchable PDF output | 256 MiB | 1,000 | 1,000 | 10 million | 16 Mi characters |

The limits describe current application checks, not guarantees that every PDF within them will fit available device memory. In native import, the source-page ceiling is separate from the OCR-page ceiling because selectable-text pages may not need OCR. Searchable PDF output applies its 1,000-page limit to the whole source document. Android's OCR bridge independently rejects payloads over 256 MiB, while Flutter applies its 128 MiB per-file read limit before invoking the bridge.
## Privacy and network behavior

- GitHub Pages processes source PDF bytes in the browser. The static deployment bundles PDF.js and the Tesseract runtime/models. If the bundled PDF.js module cannot load, its code has a pinned CDN fallback; only the PDF.js code asset is requested, never the source PDF. Normal deployment uses the bundled same-origin module.
- Offline Android copies the PDF into app-private cache for rendering, OCRs on-device and deletes the temporary input after processing. It does not send the file to a server.
- The native API processes uploads on the configured server. Use the Native backend for the native Tesseract route; a self-hosted server must have the selected Tesseract language data installed.

## Output boundaries

Browser searchable-PDF mode preserves each source page and places invisible OCR word text using the browser viewport transform. It does not reconstruct table structure or guarantee perfect reading order. Normal browser book-to-PDF output keeps raster page artwork and overlays the text captured during that layout pass; it does not restore semantic document structure. The Android offline route uses page headings to retain source-page boundaries in text-based exports.

Native reflowed PDF export renders embedded raster images (PNG, JPEG, GIF, WebP, BMP and TIFF), with 32 MiB input, 40 megapixels per image and 128 MiB aggregate normalized image data limits. Animated images use the first frame; larger images are downscaled to a maximum side of 1800 pixels. Alternative descriptions appear as text below images; unresolved or unsupported resources use a text placeholder. Rectangular text tables with 2–6 columns and up to 300 rows are rendered as wrapping grids when the available page width and row height permit; horizontal merged cells are supported, and vertical merges are kept together on a single page; invalid, oversized, nested and image-containing tables fall back to linearized rows. Safe HTTP, HTTPS and mailto links and confirmed internal chapter/footnote/backlink targets become underlined PDF link annotations. Explicitly linked semantic notes outside the EPUB spine are included once, with backlinks to every reference, unless note preservation is disabled. Invalid or ambiguous note documents are skipped. The writer resolves EPUB targets in their source spine scope; unresolved or ambiguous fragments, table-cell destinations and unsupported relative resources remain visible text. Explicit inline line breaks are retained. Ordinary XML source indentation and line wrapping collapse outside preformatted text or verse. Ordered/unordered lists retain markers, explicit numbering, nesting and task states; original list CSS and exact indentation are not reproduced. Semantic bold, italic, underline, strikeout and super/subscript are preserved with local font variants when available. Filename-inferred titles remain metadata only; an explicit metadata title matching the first visible text block is not repeated in the PDF body. Preformatted blocks retain line breaks and indentation with a local monospace font where available; long lines wrap. Quote paragraphs, verse lines, stanza spacing and explicit empty lines are retained. A5 and A6 use compact margins of 15 mm and 10 mm; A4, Letter and Legal retain 22 mm horizontal and 20 mm vertical margins. Source geometry, arbitrary CSS, original font choices and vector art are not reproduced.

Native searchable PDF output preserves the original visible page and adds selectable OCR text. This native PDF-to-PDF option is independent of ordinary reflowed PDF export. The native implementation is not used by GitHub Pages, which provides its own browser-local path. Android provides a separate offline path when PDF output, searchable text and supported auto/all OCR are selected.


## Android searchable PDF output

The optional Android PDF-to-PDF route uses PDFBox Android to retain source pages, then appends invisible text from Tesseract word results. Word rectangles are mapped from rendered pixels through the PDF crop box and page rotation. The output embeds the device's Roboto or Noto Sans font so Russian and English remain searchable on other readers.

The original input is not overwritten. Flutter's app-side file limit is 128 MiB; the native channel also guards at 256 MiB and the generated output is limited to 256 MiB. The route limits pages to 1,000, each OCR render to 10 megapixels and recognized text to 16 Mi characters. Android system-font availability and PDF operations can vary; malformed or unsupported PDFs fail instead of returning a partial copy. Saving an edited PDF invalidates existing digital signatures.

Native reflowed PDF exports include a document outline for source headings. Outline entries open the page containing the heading.
