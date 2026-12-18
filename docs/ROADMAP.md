## Stage 4.421 — bound Android OCR memory and model selection

- Serialize Android OCR operations so multiple parallel book conversions cannot render page bitmaps or initialize Tesseract concurrently in one process.
- Render Android OCR pages in RGB 565 to reduce the bounded raw bitmap allocation from up to 80 MiB to 40 MiB at 20 megapixels.
- Restrict offline OCR language values to the bundled Russian and English model set and test supported and unsupported codes.
- Keep the server OCR route and the existing PDF page, input and text limits intact.
- Synchronize package version 0.4.320, web stage 4.421 and Android build number 4421.


