## Stage 4.424 — release browser PDF page memory promptly

- Release PDF.js page resources after text extraction/OCR on every page, including pages that need no OCR and exceptional processing paths.
- Clear the OCR canvas in per-page cleanup; preserve document/worker teardown and existing safety limits.
- Synchronize package version 0.4.323, web stage 4.424 and Android build number 4424.

## Stage 4.423 — page-accurate searchable PDF overlays

- Map OCR word boxes back through PDFium page coordinates so intrinsic rotation and effective crop are reflected in placement; rotate and width-fit invisible text within each mapped box.
- Offset overlay coordinates for non-zero MediaBox origins and preserve visible page artwork and geometry.
- Close page/bitmap resources, reject in-place source overwrite, and replace output atomically from a unique temporary sibling file.
- Synchronize package version 0.4.322, web stage 4.423 and Android build number 4423.

## Stage 4.422 — searchable scanned PDF output

- Add optional PDF-to-PDF OCR output that retains the original PDF pages and overlays invisible, selectable text at recognized word positions.
- Use the existing OCR language, mode and DPI settings; enforce the 256 MiB source, 1,000-page, 10-megapixel-per-page and 16 Mi-character bounds.
- Expose the option in Desktop and native conversion API settings; leave ordinary reflowed PDF export as the default.
- Synchronize package version 0.4.321, web stage 4.422 and Android build number 4422.

## Stage 4.421 — bound Android OCR memory and model selection


