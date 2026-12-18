## Stage 4.421 — bound Android OCR memory and model selection

- Serialize Android OCR operations so multiple parallel book conversions cannot render page bitmaps or initialize Tesseract concurrently in one process.
- Cap rendered Android OCR pages at 10 megapixels and retain ARGB 8888, the bitmap format accepted by Tesseract4Android; a maximal raw page bitmap is 40 MB (about 38.2 MiB), before OCR working memory.
- Restrict offline OCR language values to the bundled Russian and English model set and test supported and unsupported codes.
- Keep the server OCR route and the existing PDF page, input and text limits intact.
- Synchronize package version 0.4.320, web stage 4.421 and Android build number 4421.


