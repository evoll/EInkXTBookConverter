# Third-party notices

## ebook-rs 0.20.x

EInkXT Book Converter optionally uses the `ebook-rs` Python extension (MIT License) for DRM-free KFX/KF10 container import/export. The project does not include or modify its source code; it depends on the published binary wheel.

Copyright (c) 2026 SV-Stark

See `licenses/ebook-rs-MIT.txt` for the full MIT license text.

## PDF OCR

The native PDF OCR renderer uses `pypdfium2` and PDFium. `pypdfium2` is Apache-2.0/BSD-3-Clause; PDFium includes additional third-party license notices. The optional OCR caller is `pytesseract`; the actual Tesseract executable and language data are installed by the operator.

The GitHub Pages build bundles Tesseract.js 6.0.1 and `tesseract.js-core` 6.1.2 under their Apache-2.0 licenses, plus the Russian and English model packages `@tesseract.js-data/rus` and `@tesseract.js-data/eng` 1.0.0 (MIT per their package metadata).

The optional searchable PDF path bundles `pdf-lib` 1.17.1 and `@pdf-lib/fontkit` 1.1.1 under MIT, plus the Latin and Cyrillic Noto Sans 400 WOFF2 files from `@fontsource/noto-sans` 5.3.1 under SIL Open Font License 1.1. These packages and fonts are vendored by the GitHub Pages workflow. Runtime and core license files are included in the site artifact. Package sources: [Tesseract.js](https://github.com/naptha/tesseract.js), [Tesseract.js core](https://github.com/naptha/tesseract.js-core), [language data](https://github.com/naptha/tessdata).

## Android searchable PDF output

Android's optional searchable-PDF writer uses PDFBox Android 2.0.27.0 (Apache License 2.0) and JP2ForAndroid 1.1.0 (BSD 2-Clause) for embedded JPEG 2000 page images. Sources: [PdfBox-Android](https://github.com/TomRoush/PdfBox-Android) and [JP2ForAndroid](https://github.com/ThalesGroup/JP2ForAndroid). Upstream license and notice texts are included in the `licenses` directory. Android system fonts are provided by the operating system and embedded in generated PDF output as needed.
