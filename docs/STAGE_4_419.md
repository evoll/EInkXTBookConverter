# Stage 4.419 — OCR for scanned PDF conversion

## User-visible behavior

- Desktop and the self-hosted native API read existing selectable PDF text and can OCR scanned pages.
- OCR mode is `auto` by default: pages with no or fewer than 24 non-whitespace selectable characters are OCRed. `all` reruns OCR for each page; `off` disables OCR. If auto OCR cannot run on a page that already has selectable text, native import keeps that text and adds a diagnostic; a textless scan reports the OCR setup error.
- The web interface adds the same mode controls, Russian/English language selection, 200/300/400 DPI and live page progress. Its static Pages build contains a pinned Tesseract.js worker, WebAssembly core, and Russian/English trained data.
- Browser OCR processes page renders in the user’s browser. OCR code and model assets are hosted beside the web application; PDF page images are not sent to a conversion server.

## Bounds and fidelity

- The browser accepts files up to 256 MiB and PDFs up to 20,000 pages. It limits OCR to 1,000 pages per file, clamps rendering to 20 megapixels per page and extracted output to 16 million characters.
- Native limits also include the existing 20,000-page and 16-million-character import caps, a 1,000-page OCR ceiling, a 40-megapixel render ceiling and a 120-second Tesseract timeout per page.
- Browser-local conversion keeps one chapter per source page; native import places recognized paragraphs in its normal body flow. Neither route restores page geometry, columns, tables, original scan images or typography.
- Native PDF export writes reflowed selectable text. Browser-local PDF export still renders image-based pages; neither route overlays OCR invisibly on the original scanned page or preserves its layout. Offline OCR in the Android app is not implemented in this stage. Android exposes mode, language and DPI through a configured self-hosted native API; the PDF is sent to that server.

## Dependencies

- Native OCR uses pypdfium2 for PDF rendering and pytesseract to call a system Tesseract executable. The PDFium renderer dependency is included in Desktop and `pdf-ocr` extras. The OCR executable and language data must be installed for native OCR.
- Browser OCR uses Tesseract.js 6.0.1, tesseract.js-core 6.1.2 and Russian/English trained-data packages, pinned and assembled by the Pages workflow.
